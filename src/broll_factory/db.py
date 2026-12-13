"""Persistência SQLite: assets, tags, embeddings e taxonomia obrigatória."""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Sequence
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast

from pydantic import BaseModel, Field, field_validator

from broll_factory.config import Settings

AssetStatus = Literal["inbox", "approved", "rejected"]
MediaType = Literal["video", "sfx"]

ALLOWED_TAG_PREFIXES: tuple[str, ...] = ("ent", "tipo", "tema", "uso", "sfx")

_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_DHASH_RE = re.compile(r"^[0-9a-fA-F]{16}$")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS assets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_path TEXT NOT NULL UNIQUE,
    sha256 TEXT NOT NULL UNIQUE,
    thumb_path TEXT,
    source_url TEXT,
    source_type TEXT NOT NULL,
    duration_sec REAL NOT NULL,
    width INTEGER NOT NULL,
    height INTEGER NOT NULL,
    has_alpha INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL CHECK(status IN ('inbox','approved','rejected')) DEFAULT 'inbox',
    title TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    last_used_at TEXT,
    use_count INTEGER NOT NULL DEFAULT 0,
    media_type TEXT NOT NULL DEFAULT 'video',
    description TEXT NOT NULL DEFAULT '',
    lufs REAL,
    peak_db REAL
);
CREATE TABLE IF NOT EXISTS tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS asset_tags (
    asset_id INTEGER NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (asset_id, tag_id)
);
CREATE TABLE IF NOT EXISTS embeddings (
    asset_id INTEGER PRIMARY KEY REFERENCES assets(id) ON DELETE CASCADE,
    model_id TEXT NOT NULL,
    dim INTEGER NOT NULL,
    vector BLOB NOT NULL
);
"""


class AssetNotFoundError(LookupError):
    """Asset inexistente para o ``asset_id`` informado."""


class DuplicateAssetError(RuntimeError):
    """``file_path`` ou ``sha256`` já cadastrado."""


def format_dhash(value: int) -> str:
    """Formata um dHash de 64 bits como hex de 16 chars (imune a overflow)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"dhash deve ser int, recebido: {value!r}")
    if not (0 <= int(value) < (1 << 64)):
        raise ValueError(f"dhash fora do intervalo de 64 bits: {value!r}")
    return f"{int(value):016x}"


def parse_dhash(raw: str) -> int:
    """Converte hex de 16 chars (canônico) de volta para o inteiro de 64 bits."""
    if not isinstance(raw, str) or not _DHASH_RE.match(raw.strip()):
        raise ValueError(f"dhash hex inválido (esperado 16 chars hex): {raw!r}")
    return int(raw.strip().lower(), 16)


def normalize_tag(raw: str) -> str:
    """Valida e normaliza uma tag ``prefixo:slug`` da taxonomia obrigatória."""
    if not isinstance(raw, str):
        raise ValueError(f"tag deve ser str, recebido: {raw!r}")
    candidate = raw.strip()
    prefix, sep, slug = candidate.partition(":")
    if sep != ":" or prefix not in ALLOWED_TAG_PREFIXES or not _SLUG_RE.match(slug):
        raise ValueError(
            f"tag inválida: {raw!r}; esperado formato prefixo:slug com prefixo "
            f"em {ALLOWED_TAG_PREFIXES} e slug ^[a-z0-9]+(?:-[a-z0-9]+)*$"
        )
    return f"{prefix}:{slug}"


def _normalize_tags(tags: Sequence[str]) -> list[str]:
    normalized = (normalize_tag(tag) for tag in tags)
    return list(dict.fromkeys(normalized))


def _parse_dt(value: str | None) -> datetime | None:
    if value is None:
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    return datetime.fromisoformat(text)


def _format_dt(value: datetime) -> str:
    return value.isoformat()


def _now_utc() -> datetime:
    return datetime.now(UTC)


class AssetCreate(BaseModel):
    """Dados de entrada para criação de um asset."""

    file_path: Path
    sha256: str
    thumb_path: Path | None = None
    source_url: str | None = None
    source_type: str
    duration_sec: float = 0.0
    width: int = 0
    height: int = 0
    has_alpha: bool = False
    status: AssetStatus = "inbox"
    title: str = ""
    media_type: MediaType = "video"
    description: str = ""
    lufs: float | None = None
    peak_db: float | None = None
    dhash: str | None = None
    created_at: datetime | None = None
    tags: list[str] = Field(default_factory=list)

    @field_validator("dhash", mode="after")
    @classmethod
    def _validate_dhash(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return format_dhash(parse_dhash(value))


class AssetRecord(BaseModel):
    """Asset persistido, com suas tags já normalizadas e ordenadas."""

    id: int
    file_path: Path
    sha256: str
    thumb_path: Path | None = None
    source_url: str | None = None
    source_type: str
    duration_sec: float
    width: int
    height: int
    has_alpha: bool = False
    status: AssetStatus = "inbox"
    title: str = ""
    media_type: MediaType = "video"
    description: str = ""
    lufs: float | None = None
    peak_db: float | None = None
    dhash: str | None = None
    created_at: datetime
    last_used_at: datetime | None = None
    use_count: int = 0
    tags: list[str] = Field(default_factory=list)

    @field_validator("dhash", mode="after")
    @classmethod
    def _validate_dhash(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return format_dhash(parse_dhash(value))


class EmbeddingRow(BaseModel):
    """Embedding persistido de um asset."""

    asset_id: int
    model_id: str
    dim: int
    vector: bytes
    last_used_at: datetime | None = None


class AssetRepository:
    """Repositório SQLite de assets (WAL, conexões sempre fechadas)."""

    def __init__(
        self,
        db_path: Path | str | Settings | None = None,
        *,
        settings: Settings | None = None,
        path: Path | str | None = None,
    ) -> None:
        resolved: Path
        chosen = settings if settings is not None else db_path
        if isinstance(chosen, Settings):
            if chosen.db_path is None:
                raise ValueError("Settings sem db_path resolvido")
            resolved = chosen.db_path
        elif chosen is not None:
            resolved = Path(str(chosen))
        elif path is not None:
            resolved = Path(str(path))
        else:
            resolved = Path("data") / "broll.db"
        self.db_path = resolved
        self.init_schema()

    # -- conexão ---------------------------------------------------------

    def _connect(self) -> sqlite3.Connection:
        if self.db_path.parent != Path(""):
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=5000")
        return conn

    def init_schema(self) -> None:
        """Cria as tabelas se ainda não existirem e migra colunas (idempotente)."""
        with closing(self._connect()) as conn:
            conn.executescript(_SCHEMA)
            columns = {
                str(row["name"])
                for row in conn.execute("PRAGMA table_info(assets)").fetchall()
            }
            migrations = {
                "media_type": "TEXT NOT NULL DEFAULT 'video'",
                "description": "TEXT NOT NULL DEFAULT ''",
                "lufs": "REAL",
                "peak_db": "REAL",
                "dhash": "TEXT",
            }
            for column, ddl in migrations.items():
                if column not in columns:
                    conn.execute(f"ALTER TABLE assets ADD COLUMN {column} {ddl}")
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_assets_media_type_status "
                "ON assets(media_type, status)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_assets_media_type_dhash "
                "ON assets(media_type, dhash)"
            )
            conn.commit()

    # -- helpers ---------------------------------------------------------

    @staticmethod
    def _tags_for(conn: sqlite3.Connection, asset_ids: Sequence[int]) -> dict[int, list[str]]:
        result: dict[int, list[str]] = {asset_id: [] for asset_id in asset_ids}
        if not asset_ids:
            return result
        placeholders = ",".join("?" for _ in asset_ids)
        rows = conn.execute(
            "SELECT at.asset_id AS asset_id, t.name AS name "
            "FROM asset_tags at JOIN tags t ON t.id = at.tag_id "
            f"WHERE at.asset_id IN ({placeholders}) ORDER BY at.asset_id, t.name",
            tuple(int(a) for a in asset_ids),
        ).fetchall()
        for row in rows:
            result[int(row["asset_id"])].append(str(row["name"]))
        return result

    def _record_from_row(
        self, conn: sqlite3.Connection, row: sqlite3.Row
    ) -> AssetRecord:
        tags = self._tags_for(conn, [int(row["id"])])[int(row["id"])]
        return self._row_to_record(row, tags)

    @staticmethod
    def _row_to_record(row: sqlite3.Row, tags: list[str]) -> AssetRecord:
        status = str(row["status"])
        if status not in ("inbox", "approved", "rejected"):
            raise ValueError(f"status inválido no banco: {status!r}")
        keys = set(row.keys())

        def col(name: str, default: object = None) -> object:
            return row[name] if name in keys else default

        media_type_value = col("media_type", "video")
        media_type = str(media_type_value or "video")
        if media_type not in ("video", "sfx"):
            raise ValueError(f"media_type inválido no banco: {media_type!r}")
        lufs_value = col("lufs")
        peak_value = col("peak_db")
        thumb = row["thumb_path"]
        return AssetRecord(
            id=int(row["id"]),
            file_path=Path(str(row["file_path"])),
            sha256=str(row["sha256"]),
            thumb_path=Path(str(thumb)) if thumb is not None else None,
            source_url=str(row["source_url"]) if row["source_url"] is not None else None,
            source_type=str(row["source_type"]),
            duration_sec=float(row["duration_sec"]),
            width=int(row["width"]),
            height=int(row["height"]),
            has_alpha=bool(int(row["has_alpha"])),
            status=status,  # type: ignore[arg-type]
            title=str(row["title"] or ""),
            media_type=media_type,  # type: ignore[arg-type]
            description=str(col("description", "") or ""),
            lufs=float(lufs_value) if isinstance(lufs_value, (int, float)) else None,
            peak_db=float(peak_value) if isinstance(peak_value, (int, float)) else None,
            dhash=str(col("dhash")) if col("dhash") is not None else None,
            created_at=_parse_dt(str(row["created_at"])) or _now_utc(),
            last_used_at=_parse_dt(
                str(row["last_used_at"]) if row["last_used_at"] is not None else None
            ),
            use_count=int(row["use_count"]),
            tags=list(tags),
        )

    @staticmethod
    def _insert_tags(conn: sqlite3.Connection, asset_id: int, tags: Sequence[str]) -> None:
        for tag in tags:
            conn.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (tag,))
            tag_row = conn.execute("SELECT id FROM tags WHERE name = ?", (tag,)).fetchone()
            if tag_row is None:
                raise RuntimeError(f"falha ao inserir tag {tag!r}")
            conn.execute(
                "INSERT OR IGNORE INTO asset_tags (asset_id, tag_id) VALUES (?, ?)",
                (asset_id, int(tag_row["id"])),
            )

    def _require(self, conn: sqlite3.Connection, asset_id: int) -> sqlite3.Row:
        row = conn.execute("SELECT * FROM assets WHERE id = ?", (asset_id,)).fetchone()
        if row is None:
            raise AssetNotFoundError(f"asset não encontrado: {asset_id}")
        return cast(sqlite3.Row, row)

    # -- CRUD ------------------------------------------------------------

    def create_asset(
        self, payload: AssetCreate, tags: Sequence[str] = ()
    ) -> AssetRecord:
        normalized = _normalize_tags([*list(payload.tags), *list(tags)])
        sha256 = payload.sha256.strip()
        if not sha256:
            raise ValueError("sha256 não pode ser vazio")
        created_at = payload.created_at or _now_utc()
        with closing(self._connect()) as conn, conn:
            try:
                cursor = conn.execute(
                    "INSERT INTO assets (file_path, sha256, thumb_path, source_url, "
                    "source_type, duration_sec, width, height, has_alpha, status, "
                    "title, created_at, last_used_at, use_count, media_type, "
                    "description, lufs, peak_db, dhash) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, 0, ?, ?, ?, ?, ?)",
                    (
                        str(payload.file_path),
                        sha256,
                        str(payload.thumb_path) if payload.thumb_path else None,
                        payload.source_url,
                        payload.source_type,
                        float(payload.duration_sec),
                        int(payload.width),
                        int(payload.height),
                        1 if payload.has_alpha else 0,
                        payload.status,
                        payload.title,
                        _format_dt(created_at),
                        payload.media_type,
                        payload.description,
                        float(payload.lufs) if payload.lufs is not None else None,
                        float(payload.peak_db) if payload.peak_db is not None else None,
                        payload.dhash,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise DuplicateAssetError(
                    f"asset duplicado (file_path ou sha256 já existe): {exc}"
                ) from exc
            if cursor.lastrowid is None:
                raise RuntimeError("falha ao obter id do asset inserido")
            asset_id = int(cursor.lastrowid)
            self._insert_tags(conn, asset_id, normalized)
        record = self.get_asset(asset_id)
        if record is None:
            raise AssetNotFoundError(f"asset não encontrado após inserção: {asset_id}")
        return record

    def get_asset(self, asset_id: int) -> AssetRecord | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM assets WHERE id = ?", (asset_id,)
            ).fetchone()
            if row is None:
                return None
            return self._record_from_row(conn, row)

    def get_by_sha256(self, sha256: str) -> AssetRecord | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM assets WHERE sha256 = ?", (sha256.strip(),)
            ).fetchone()
            if row is None:
                return None
            return self._record_from_row(conn, row)

    def list_assets(
        self,
        status: AssetStatus | None = None,
        tags: Sequence[str] | None = None,
        limit: int = 100,
        offset: int = 0,
        media_type: MediaType | None = None,
    ) -> list[AssetRecord]:
        normalized_tags = _normalize_tags(list(tags)) if tags else []
        if limit < 0 or offset < 0:
            raise ValueError("limit e offset devem ser >= 0")
        if media_type is not None and media_type not in ("video", "sfx"):
            raise ValueError(f"media_type inválido: {media_type!r}")
        clauses: list[str] = []
        params: list[object] = []
        if status is not None:
            clauses.append("a.status = ?")
            params.append(status)
        if media_type is not None:
            clauses.append("a.media_type = ?")
            params.append(media_type)
        for tag in normalized_tags:
            clauses.append(
                "EXISTS (SELECT 1 FROM asset_tags at JOIN tags t ON t.id = at.tag_id "
                "WHERE at.asset_id = a.id AND t.name = ?)"
            )
            params.append(tag)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        query = (
            "SELECT a.* FROM assets a "
            f"{where} ORDER BY a.id LIMIT ? OFFSET ?"
        )
        params.extend([int(limit), int(offset)])
        with closing(self._connect()) as conn:
            rows = conn.execute(query, params).fetchall()
            if not rows:
                return []
            tags_by_asset = self._tags_for(conn, [int(r["id"]) for r in rows])
            return [
                self._row_to_record(row, tags_by_asset[int(row["id"])]) for row in rows
            ]

    def set_status(self, asset_id: int, status: AssetStatus) -> AssetRecord:
        if status not in ("inbox", "approved", "rejected"):
            raise ValueError(f"status inválido: {status!r}")
        with closing(self._connect()) as conn, conn:
            self._require(conn, asset_id)
            conn.execute(
                "UPDATE assets SET status = ? WHERE id = ?", (status, asset_id)
            )
        record = self.get_asset(asset_id)
        if record is None:
            raise AssetNotFoundError(f"asset não encontrado: {asset_id}")
        return record

    def replace_tags(self, asset_id: int, tags: Sequence[str]) -> AssetRecord:
        normalized = _normalize_tags(list(tags))
        with closing(self._connect()) as conn, conn:
            self._require(conn, asset_id)
            conn.execute("DELETE FROM asset_tags WHERE asset_id = ?", (asset_id,))
            self._insert_tags(conn, asset_id, normalized)
        record = self.get_asset(asset_id)
        if record is None:
            raise AssetNotFoundError(f"asset não encontrado: {asset_id}")
        return record

    def mark_used(
        self, asset_id: int, used_at: datetime | None = None
    ) -> AssetRecord:
        moment = used_at or _now_utc()
        with closing(self._connect()) as conn, conn:
            self._require(conn, asset_id)
            conn.execute(
                "UPDATE assets SET last_used_at = ?, use_count = use_count + 1 "
                "WHERE id = ?",
                (_format_dt(moment), asset_id),
            )
        record = self.get_asset(asset_id)
        if record is None:
            raise AssetNotFoundError(f"asset não encontrado: {asset_id}")
        return record

    def upsert_embedding(
        self, asset_id: int, model_id: str, vector: bytes, dim: int
    ) -> None:
        if not model_id.strip():
            raise ValueError("model_id não pode ser vazio")
        if dim < 1:
            raise ValueError("dim deve ser >= 1")
        if not vector:
            raise ValueError("vector não pode ser vazio")
        with closing(self._connect()) as conn, conn:
            self._require(conn, asset_id)
            conn.execute(
                "INSERT INTO embeddings (asset_id, model_id, dim, vector) "
                "VALUES (?, ?, ?, ?) "
                "ON CONFLICT(asset_id) DO UPDATE SET model_id = excluded.model_id, "
                "dim = excluded.dim, vector = excluded.vector",
                (asset_id, model_id, int(dim), bytes(vector)),
            )

    def load_embeddings(
        self,
        status: AssetStatus | None = "approved",
        tags: Sequence[str] | None = None,
        media_type: MediaType | None = None,
    ) -> list[EmbeddingRow]:
        normalized_tags = _normalize_tags(list(tags)) if tags else []
        if media_type is not None and media_type not in ("video", "sfx"):
            raise ValueError(f"media_type inválido: {media_type!r}")
        clauses: list[str] = []
        params: list[object] = []
        if status is not None:
            clauses.append("a.status = ?")
            params.append(status)
        if media_type is not None:
            clauses.append("a.media_type = ?")
            params.append(media_type)
        for tag in normalized_tags:
            clauses.append(
                "EXISTS (SELECT 1 FROM asset_tags at JOIN tags t ON t.id = at.tag_id "
                "WHERE at.asset_id = a.id AND t.name = ?)"
            )
            params.append(tag)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        query = (
            "SELECT e.asset_id, e.model_id, e.dim, e.vector, a.last_used_at "
            "FROM embeddings e JOIN assets a ON a.id = e.asset_id "
            f"{where} ORDER BY e.asset_id"
        )
        with closing(self._connect()) as conn:
            rows = conn.execute(query, params).fetchall()
        return [
            EmbeddingRow(
                asset_id=int(row["asset_id"]),
                model_id=str(row["model_id"]),
                dim=int(row["dim"]),
                vector=bytes(row["vector"]),
                last_used_at=_parse_dt(
                    str(row["last_used_at"]) if row["last_used_at"] is not None else None
                ),
            )
            for row in rows
        ]

    def list_dhashes(
        self,
        media_type: MediaType = "video",
        statuses: Sequence[AssetStatus] = ("inbox", "approved"),
    ) -> list[tuple[int, int]]:
        """Pares ``(asset_id, dhash_int)`` com hash persistido nos status dados."""
        if media_type not in ("video", "sfx"):
            raise ValueError(f"media_type inválido: {media_type!r}")
        status_list = list(statuses)
        for status in status_list:
            if status not in ("inbox", "approved", "rejected"):
                raise ValueError(f"status inválido: {status!r}")
        if not status_list:
            return []
        placeholders = ",".join("?" for _ in status_list)
        query = (
            "SELECT id, dhash FROM assets WHERE media_type = ? "
            f"AND status IN ({placeholders}) AND dhash IS NOT NULL ORDER BY id"
        )
        with closing(self._connect()) as conn:
            rows = conn.execute(query, [media_type, *status_list]).fetchall()
        return [(int(row["id"]), parse_dhash(str(row["dhash"]))) for row in rows]

    def update_dhash(self, asset_id: int, dhash_hex: str) -> AssetRecord:
        """Grava o dHash canônico de um asset existente."""
        canonical = format_dhash(parse_dhash(dhash_hex))
        with closing(self._connect()) as conn, conn:
            self._require(conn, int(asset_id))
            conn.execute(
                "UPDATE assets SET dhash = ? WHERE id = ?", (canonical, int(asset_id))
            )
        record = self.get_asset(int(asset_id))
        if record is None:
            raise AssetNotFoundError(f"asset não encontrado: {asset_id}")
        return record

    def search_assets_by_text(
        self,
        query: str,
        media_type: MediaType = "sfx",
        status: AssetStatus = "approved",
        tags: Sequence[str] | None = None,
        limit: int = 20,
    ) -> list[AssetRecord]:
        """Busca textual case-insensitive em título, descrição e tags."""
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query de busca textual não pode ser vazia")
        if media_type not in ("video", "sfx"):
            raise ValueError(f"media_type inválido: {media_type!r}")
        if limit < 0:
            raise ValueError("limit deve ser >= 0")
        if limit == 0:
            return []
        terms = [term for term in re.findall(r"[a-z0-9]+", query.lower()) if term]
        if not terms:
            return []
        candidates = self.list_assets(
            status=status,
            tags=list(tags) if tags else None,
            limit=100000,
            media_type=media_type,
        )
        results: list[AssetRecord] = []
        for asset in candidates:
            haystacks = [
                asset.title.lower(),
                asset.description.lower(),
                *(tag.lower() for tag in asset.tags),
            ]
            if any(term in haystack for term in terms for haystack in haystacks):
                results.append(asset)
            if len(results) >= int(limit):
                break
        return results

    def list_all_tags(self) -> list[str]:
        """Todas as tags cadastradas, ordenadas (apoio a ``list_entities``)."""
        with closing(self._connect()) as conn:
            rows = conn.execute("SELECT name FROM tags ORDER BY name").fetchall()
        return [str(row["name"]) for row in rows]

    def delete_asset(self, asset_id: int) -> bool:
        with closing(self._connect()) as conn, conn:
            cursor = conn.execute("DELETE FROM assets WHERE id = ?", (asset_id,))
            deleted = cursor.rowcount
        return deleted > 0


__all__ = [
    "ALLOWED_TAG_PREFIXES",
    "AssetCreate",
    "AssetNotFoundError",
    "AssetRecord",
    "AssetRepository",
    "AssetStatus",
    "DuplicateAssetError",
    "EmbeddingRow",
    "MediaType",
    "format_dhash",
    "normalize_tag",
    "parse_dhash",
]
