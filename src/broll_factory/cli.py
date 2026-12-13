"""CLI unificada ``broll-factory`` (argparse)."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from pydantic import ValidationError

from broll_factory.config import Settings
from broll_factory.db import AssetRepository, normalize_tag
from broll_factory.extractors.tweet import TweetData, download_image_as_data_uri
from broll_factory.pipeline.ingest import IngestPipeline
from broll_factory.render.renderer import (
    RenderOptions,
    Site3DPayload,
    TweetCardPayload,
    render_site_3d,
    render_tweet_card,
)
from broll_factory.search.embedder import SemanticSearchEngine, SiglipEmbedder


def _settings_from_args(args: argparse.Namespace) -> Settings:
    data_dir = getattr(args, "data_dir", None)
    if data_dir is not None:
        return Settings(data_dir=Path(data_dir))
    return Settings()


def _build_repo(settings: Settings) -> AssetRepository:
    settings.ensure_dirs()
    repo = AssetRepository(settings)
    repo.init_schema()
    return repo


def _build_engine(settings: Settings, repo: AssetRepository) -> SemanticSearchEngine:
    return SemanticSearchEngine(repo, SiglipEmbedder(settings))


def _build_pipeline(
    settings: Settings, repo: AssetRepository, no_embed: bool = False
) -> IngestPipeline:
    embedder = None if no_embed else SiglipEmbedder(settings)
    return IngestPipeline(settings, repo, embedder)


def _err(message: str) -> int:
    print(message, file=sys.stderr)
    return 1


def _validate_tags(tags: Sequence[str]) -> list[str]:
    return [normalize_tag(tag) for tag in tags]


# -- comandos ----------------------------------------------------------------


def _cmd_init(args: argparse.Namespace) -> int:
    settings = _settings_from_args(args)
    settings.ensure_dirs()
    repo = _build_repo(settings)
    if getattr(args, "json", False):
        print(
            json.dumps(
                {
                    "data_dir": str(settings.data_dir),
                    "db_path": str(repo.db_path),
                },
                ensure_ascii=False,
            )
        )
    else:
        print(f"initialized: {repo.db_path}")
    return 0


def _cmd_ingest(args: argparse.Namespace) -> int:
    urls = [str(url) for url in args.urls]
    if not urls:
        print("nenhuma URL informada", file=sys.stderr)
        return 2
    try:
        tags = _validate_tags(list(args.tag or []))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    pipeline = _build_pipeline(settings, repo, no_embed=bool(args.no_embed))
    try:
        report = pipeline.ingest_urls_batch(
            urls,
            extra_tags=tags,
            alpha=bool(args.alpha),
            include_ken_burns=bool(args.ken_burns),
        )
    except Exception as exc:
        print(f"erro ao ingerir URLs: {exc}", file=sys.stderr)
        return 2
    if getattr(args, "json", False):
        dump = getattr(report, "model_dump_json", None)
        if callable(dump):
            print(dump())
        else:
            print(json.dumps(report, ensure_ascii=False, default=str))
    else:
        print(f"criados: {len(report.created)}")
        for url, error_type, message in report.errors:
            print(f"{url}: {error_type}: {message}", file=sys.stderr)
    return 0 if not report.errors else 2


def _cmd_slice_entity(args: argparse.Namespace) -> int:
    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    pipeline = _build_pipeline(settings, repo, no_embed=bool(args.no_embed))
    try:
        records = pipeline.ingest_entity_video(
            str(args.url_or_path),
            str(args.entity),
            max_clips=int(args.max_clips),
            auto_approve=bool(args.approve),
        )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"erro ao fatiar entidade: {exc}", file=sys.stderr)
        return 1
    if getattr(args, "json", False):
        print(json.dumps([record.id for record in records], ensure_ascii=False))
    else:
        print(f"criados: {len(records)}")
    return 0


def _load_tweet_data(path: Path) -> TweetData:
    content = path.read_text(encoding="utf-8")
    try:
        return TweetData.model_validate_json(content)
    except ValidationError:
        parsed: object = json.loads(content)
        if isinstance(parsed, dict) and isinstance(parsed.get("tweet"), dict):
            nested = parsed["tweet"]
            return TweetData.model_validate(nested)
        if isinstance(parsed, dict) and isinstance(parsed.get("user"), dict):
            user = parsed["user"]
            media_urls: list[str] = []
            entities = parsed.get("entities")
            if isinstance(entities, dict) and isinstance(entities.get("media"), list):
                for item in entities["media"]:
                    if isinstance(item, dict):
                        candidate = item.get("media_url_https") or item.get("media_url")
                        if isinstance(candidate, str):
                            media_urls.append(candidate)
            handle = str(user.get("screen_name") or "")
            tweet_id = str(parsed.get("id_str") or parsed.get("id") or "")
            avatar = user.get("profile_image_url_https") or user.get("profile_image_url")
            return TweetData(
                tweet_id=tweet_id,
                author_name=str(user.get("name") or ""),
                author_handle=handle,
                text=str(parsed.get("text") or ""),
                created_at=str(parsed.get("created_at") or ""),
                verified=bool(user.get("verified", False)),
                avatar_url=avatar if isinstance(avatar, str) else None,
                media_urls=media_urls,
                source_url=f"https://x.com/{handle}/status/{tweet_id}",
            )
        raise


def _cmd_render_tweet(args: argparse.Namespace) -> int:
    json_path = Path(args.json)
    output_path = Path(args.out)
    if not json_path.exists():
        print(f"arquivo JSON não encontrado: {json_path}", file=sys.stderr)
        return 1
    try:
        tweet = _load_tweet_data(json_path)
    except (ValidationError, ValueError, OSError) as exc:
        print(f"JSON de tweet inválido: {exc}", file=sys.stderr)
        return 1
    settings = _settings_from_args(args)
    avatar_uri = (
        download_image_as_data_uri(tweet.avatar_url) if tweet.avatar_url else None
    )
    media_uri: str | None = None
    if tweet.media_urls:
        media_uri = download_image_as_data_uri(tweet.media_urls[0])
    payload = TweetCardPayload(
        author_name=tweet.author_name,
        author_handle=tweet.author_handle,
        text=tweet.text,
        created_at=tweet.created_at,
        verified=bool(tweet.verified),
        avatar_data_uri=avatar_uri,
        media_data_uri=media_uri,
        likes=tweet.likes,
        retweets=tweet.retweets,
        alpha=bool(args.alpha),
    )
    try:
        render_tweet_card(
            payload,
            output_path,
            RenderOptions(
                duration_sec=float(args.duration),
                alpha=bool(args.alpha),
                encoder=settings.video_encoder,
            ),
        )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"erro ao renderizar tweet: {exc}", file=sys.stderr)
        return 1
    if getattr(args, "json_output", False):
        print(json.dumps({"output": str(output_path)}, ensure_ascii=False))
    else:
        print(str(output_path))
    return 0


def _cmd_render_site(args: argparse.Namespace) -> int:
    screenshot = Path(args.screenshot)
    output_path = Path(args.out)
    if not screenshot.exists():
        print(f"screenshot não encontrado: {screenshot}", file=sys.stderr)
        return 1
    settings = _settings_from_args(args)
    payload = Site3DPayload(
        screenshot_path=screenshot,
        title=str(args.title or ""),
        url_label=str(args.url_label or ""),
        alpha=bool(args.alpha),
    )
    try:
        render_site_3d(
            payload,
            output_path,
            RenderOptions(
                duration_sec=float(args.duration),
                alpha=bool(args.alpha),
                encoder=settings.video_encoder,
            ),
        )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"erro ao renderizar site 3d: {exc}", file=sys.stderr)
        return 1
    print(str(output_path))
    return 0


def _cmd_search(args: argparse.Namespace) -> int:
    query = str(args.query)
    if not query.strip():
        print("query de busca vazia", file=sys.stderr)
        return 2
    try:
        tags = _validate_tags(list(args.tag or []))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    engine = _build_engine(settings, repo)
    try:
        hits = engine.search(query, tags=tags or None, limit=int(args.limit))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except RuntimeError as exc:
        print(f"erro na busca: {exc}", file=sys.stderr)
        return 1
    if getattr(args, "json", False):
        print(json.dumps([hit.model_dump(mode="json") for hit in hits], ensure_ascii=False))
    else:
        for hit in hits:
            file_path = hit.asset.file_path if hit.asset is not None else ""
            print(f"#{hit.asset_id} score={hit.score:.4f} {file_path}")
        if not hits:
            print("nenhum resultado")
    return 0


def _cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    from broll_factory.api.server import create_app

    settings = _settings_from_args(args)
    repo = _build_repo(settings)
    engine = _build_engine(settings, repo)
    pipeline = _build_pipeline(settings, repo, no_embed=False)
    app = create_app(settings, repo, engine, pipeline)
    host = str(args.host or settings.api_host)
    port = int(args.port or settings.api_port)
    uvicorn.run(app, host=host, port=port)
    return 0


def _cmd_mcp(args: argparse.Namespace) -> int:
    from broll_factory.mcp_server import run_mcp_server

    settings = _settings_from_args(args)
    run_mcp_server(settings)
    return 0


# -- parser ------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--data-dir", type=Path, default=None, help="diretório de dados (default: data)"
    )

    parser = argparse.ArgumentParser(
        prog="broll-factory", description="broll-factory — biblioteca local de B-rolls"
    )
    subparsers = parser.add_subparsers(dest="command")

    p_init = subparsers.add_parser("init", parents=[common], help="criar diretórios e schema")
    p_init.add_argument("--json", action="store_true")
    p_init.set_defaults(handler=_cmd_init)

    p_ingest = subparsers.add_parser("ingest", parents=[common], help="ingerir URLs")
    p_ingest.add_argument("urls", nargs="+")
    p_ingest.add_argument("--tag", action="append", default=[])
    p_ingest.add_argument("--alpha", action="store_true")
    p_ingest.add_argument("--ken-burns", action="store_true")
    p_ingest.add_argument("--no-embed", action="store_true")
    p_ingest.add_argument("--json", action="store_true")
    p_ingest.set_defaults(handler=_cmd_ingest)

    p_slice = subparsers.add_parser(
        "slice-entity", parents=[common], help="criar biblioteca de uma entidade"
    )
    p_slice.add_argument("url_or_path")
    p_slice.add_argument("--entity", required=True)
    p_slice.add_argument("--max-clips", type=int, default=30)
    p_slice.add_argument("--approve", action="store_true")
    p_slice.add_argument("--no-embed", action="store_true")
    p_slice.add_argument("--json", action="store_true")
    p_slice.set_defaults(handler=_cmd_slice_entity)

    p_tweet = subparsers.add_parser(
        "render-tweet", parents=[common], help="renderizar tweet de JSON local"
    )
    p_tweet.add_argument("--json", required=True, dest="json")
    p_tweet.add_argument("--out", required=True)
    p_tweet.add_argument("--alpha", action="store_true")
    p_tweet.add_argument("--duration", type=float, default=5.0)
    p_tweet.add_argument("--json-output", action="store_true")
    p_tweet.set_defaults(handler=_cmd_render_tweet)

    p_site = subparsers.add_parser(
        "render-site", parents=[common], help="renderizar site 3D de screenshot"
    )
    p_site.add_argument("--screenshot", required=True)
    p_site.add_argument("--out", required=True)
    p_site.add_argument("--title", default="")
    p_site.add_argument("--url-label", default="")
    p_site.add_argument("--alpha", action="store_true")
    p_site.add_argument("--duration", type=float, default=5.0)
    p_site.set_defaults(handler=_cmd_render_site)

    p_search = subparsers.add_parser("search", parents=[common], help="busca semântica")
    p_search.add_argument("query")
    p_search.add_argument("--tag", action="append", default=[])
    p_search.add_argument("--limit", type=int, default=5)
    p_search.add_argument("--json", action="store_true")
    p_search.set_defaults(handler=_cmd_search)

    p_serve = subparsers.add_parser("serve", parents=[common], help="API + UI local")
    p_serve.add_argument("--host", default=None)
    p_serve.add_argument("--port", type=int, default=None)
    p_serve.set_defaults(handler=_cmd_serve)

    p_mcp = subparsers.add_parser("mcp", parents=[common], help="servidor MCP (stdio)")
    p_mcp.set_defaults(handler=_cmd_mcp)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        return 2
    return int(handler(args))


if __name__ == "__main__":
    raise SystemExit(main())
