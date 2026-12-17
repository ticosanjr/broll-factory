"""Testes da Fase 4 v0.13.0: design system, ícones SVG, ajuda e componentes DOM."""

from __future__ import annotations

import re
from pathlib import Path
from typing import cast

import pytest
from conftest import FakeEmbedder, FakePipeline
from fastapi.testclient import TestClient

from broll_factory.api.server import create_app
from broll_factory.config import Settings
from broll_factory.db import AssetRepository
from broll_factory.pipeline.ingest import IngestPipeline
from broll_factory.search.embedder import SemanticSearchEngine

_STATIC_DIR = (
    Path(__file__).resolve().parents[1]
    / "src"
    / "broll_factory"
    / "api"
    / "static"
)

_REQUIRED_ICONS = [
    "curadoria",
    "collection",
    "ingest",
    "entities",
    "script",
    "preferences",
    "system",
    "video",
    "image",
    "sfx",
    "music",
    "template",
    "tag",
    "folder",
    "sub_folder",
    "approve",
    "reject",
    "copy_tags",
    "merge",
    "replace",
    "dice",
    "upload",
    "link",
    "help",
    "play",
    "download",
    "copy",
    "kdenlive",
    "chevron",
]


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    settings = Settings(data_dir=tmp_path / "data", video_encoder="libx264")
    settings.ensure_dirs()
    repo = AssetRepository(settings)
    engine = SemanticSearchEngine(repo, FakeEmbedder())
    app = create_app(
        settings,
        repo,
        engine,
        cast(IngestPipeline, FakePipeline(repo)),
    )
    return TestClient(app)


def test_v13_static_assets_no_innerhtml_cdn_and_layout_rules(
    client: TestClient,
) -> None:
    index = client.get("/")
    assert index.status_code == 200
    html = index.text
    styles_response = client.get("/static/styles.css")
    icons_response = client.get("/static/icons.js")
    helpers_response = client.get("/static/ui_helpers.js")
    assert styles_response.status_code == 200
    assert icons_response.status_code == 200
    assert helpers_response.status_code == 200

    css = styles_response.text
    icons = icons_response.text
    helpers = helpers_response.text
    combined = (html + css + icons + helpers).lower()
    for marker in [
        "https://cdn",
        "unpkg",
        "jsdelivr",
        "fonts.googleapis",
    ]:
        assert marker not in combined
    for text in (html, icons, helpers):
        assert "innerHTML" not in text
    assert "document.createElementNS" in icons
    assert "window.__BrollIcons" in icons
    assert "/static/icons.js" in html
    assert "/static/curation_ui.js" in html

    queue_rule = re.search(r"#queue\s*\{([^}]*)\}", css)
    assert queue_rule is not None
    queue_css = queue_rule.group(1)
    assert "display: grid" in queue_css
    assert re.search(
        r"grid-template-columns:\s*repeat\(auto-fill,\s*minmax\((?:min\()?360px",
        queue_css,
    )
    assert "gap: 18px" in queue_css
    assert "align-items: start" in queue_css

    gallery_rule = re.search(r"#gallery-grid\s*\{([^}]*)\}", css)
    assert gallery_rule is not None
    gallery_css = gallery_rule.group(1)
    assert "display: grid" in gallery_css
    assert re.search(
        r"grid-template-columns:\s*repeat\(auto-fill,\s*minmax\((?:min\()?340px",
        gallery_css,
    )
    assert "gap: 18px" in gallery_css
    assert "align-items: start" in gallery_css
    assert "min-height: 210px" in css
    assert "max-height: 260px" in css
    assert "object-fit: contain" in css
    assert "background: #000" in css
    for selector in [
        ".help-tip",
        ".help-popover",
        ".card-details",
        ".tag-quick-panel",
        ".label-tree",
        ".sidebar",
        ".tab-panel",
    ]:
        assert selector in css
    assert "@media (max-width: 800px)" in css


def test_v13_dom_tabs_renames_tooltips_and_preferences(client: TestClient) -> None:
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright

    html = client.get("/").text
    assert "Inbox" not in html
    assert "FCPXML" not in html
    assert "Visualizar" not in html

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.set_content(html)
            tabs = page.eval_on_selector_all(
                "#tabs .tab-btn",
                """els => els.map(e => ({
                    tab: e.dataset.tab,
                    text: (e.textContent || "").replace(/\\s+/g, " ").trim(),
                    hasIcon: Boolean(e.querySelector("svg.ui-icon")),
                    tooltip: e.getAttribute("data-tooltip") || ""
                }))""",
            )
            assert [item["tab"] for item in tabs] == [
                "inbox",
                "gallery",
                "ingest",
                "entities",
                "script",
                "preferences",
                "system",
            ]
            expected_labels = [
                "Curadoria",
                "Collection",
                "Criação & Ingestão",
                "Entidades & YouTube",
                "Roteiro & Sugestões",
                "Preferências & Taxonomia",
                "Diagnóstico & Logs",
            ]
            for item, label in zip(tabs, expected_labels, strict=True):
                assert label in item["text"]
                assert item["hasIcon"] is True
                assert item["tooltip"]

            panels = page.eval_on_selector_all(
                ".tab-panel",
                """els => els.map(e => ({
                    id: e.id,
                    helpTips: e.querySelectorAll(".help-tip[data-help][aria-label='Ajuda']").length,
                    tooltips: e.querySelectorAll("[data-tooltip]").length
                }))""",
            )
            assert [panel["id"] for panel in panels] == [
                "tab-inbox",
                "tab-gallery",
                "tab-ingest",
                "tab-entities",
                "tab-script",
                "tab-preferences",
                "tab-system",
            ]
            for panel in panels:
                assert panel["helpTips"] >= 1
                assert panel["tooltips"] >= 5

            missing_tooltips = page.evaluate(
                """() => {
                    const nodes = document.querySelectorAll(
                        "h2, h3, h4, input, select, textarea, button"
                    );
                    const missing = [];
                    nodes.forEach(node => {
                        if (node.classList.contains("help-tip")) { return; }
                        if (!node.hasAttribute("data-tooltip")) {
                            missing.push(node.tagName + "#" + (node.id || ""));
                        }
                    });
                    return missing;
                }"""
            )
            assert missing_tooltips == []

            gallery_admin = page.evaluate(
                """() => {
                    const gallery = document.getElementById("tab-gallery");
                    const prefs = document.getElementById("tab-preferences");
                    return {
                        galleryHasAdmin: Boolean(
                            gallery.querySelector("#tags-manage-list")
                            || gallery.querySelector("#labels-manager-list")
                            || gallery.querySelector("#label-create-name")
                            || gallery.querySelector("#collection-manage-panel")
                        ),
                        galleryText: gallery.textContent || "",
                        prefsHasLabels: Boolean(prefs.querySelector("#labels-manager-list")),
                        prefsHasTags: Boolean(prefs.querySelector("#tags-manage-list")),
                        prefsHasParent: Boolean(prefs.querySelector("#label-create-parent")),
                        prefsHasWallpapers: Boolean(prefs.querySelector("#wallpaper-library-grid"))
                    };
                }"""
            )
            assert gallery_admin["galleryHasAdmin"] is False
            assert "Gerenciar Tags" not in gallery_admin["galleryText"]
            assert gallery_admin["prefsHasLabels"] is True
            assert gallery_admin["prefsHasTags"] is True
            assert gallery_admin["prefsHasParent"] is True
            assert gallery_admin["prefsHasWallpapers"] is True
            assert page.locator("#gallery-label-tree.label-tree").count() == 1
            assert page.locator("#queue").count() == 1
            assert page.locator("#gallery-grid").count() == 1
        finally:
            browser.close()


def test_v13_icons_help_popover_label_tree_and_quick_tags() -> None:
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright

    styles_path = str(_STATIC_DIR / "styles.css")
    icons_path = str(_STATIC_DIR / "icons.js")
    helpers_path = str(_STATIC_DIR / "ui_helpers.js")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 640, "height": 480})
            page.set_content(
                """<!DOCTYPE html><html><body>
                <h2 id="help-heading" data-tooltip="Explicação do título da seção">Título</h2>
                <button type="button" id="edge-help" class="help-tip"
                  data-help="Explicação detalhada acessível do campo"
                  aria-label="Ajuda"
                  style="position:absolute;left:596px;top:24px">?</button>
                <div id="label-mount"></div>
                <div id="tag-mount"></div>
                </body></html>"""
            )
            page.add_style_tag(path=styles_path)
            page.add_script_tag(path=icons_path)
            page.add_script_tag(path=helpers_path)

            icon_results = page.evaluate(
                """(names) => {
                    const api = window.__BrollIcons;
                    if (!api || typeof api.svg !== "function") { return null; }
                    return names.map(name => {
                        const node = api.svg(name, 16);
                        return {
                            name,
                            tag: node.tagName.toLowerCase(),
                            children: node.childElementCount,
                            width: node.getAttribute("width"),
                            inNames: api.names.indexOf(name) !== -1
                        };
                    });
                }""",
                _REQUIRED_ICONS,
            )
            assert icon_results is not None
            for item in icon_results:
                assert item["tag"] == "svg"
                assert item["children"] >= 1
                assert item["width"] == "16"
                assert item["inNames"] is True

            page.click("#edge-help")
            popover = page.locator(".help-popover")
            assert popover.is_visible()
            assert "Explicação detalhada" in popover.inner_text()
            box = popover.bounding_box()
            assert box is not None
            assert box["x"] >= 0
            assert box["x"] + box["width"] <= 640 + 0.5
            assert box["y"] >= 0
            page.keyboard.press("Escape")
            assert not popover.is_visible()

            page.click("#edge-help")
            assert popover.is_visible()
            page.mouse.click(8, 420)
            assert not popover.is_visible()

            page.hover("#help-heading")
            assert popover.is_visible()
            assert "Explicação do título" in popover.inner_text()
            page.mouse.move(10, 440)
            page.wait_for_timeout(240)
            assert not popover.is_visible()

            tree_result = page.evaluate(
                """() => {
                    window.__treeClicked = "";
                    const tree = window.__BrollUI.renderLabelTree([
                        { slug: "canal", name: "Canal", color: "#4f8cff",
                          parent_slug: null, full_path: "canal", asset_count: 2 },
                        { slug: "ia", name: "IA", color: "#ff8800",
                          parent_slug: "canal", full_path: "canal/ia", asset_count: 1 },
                        { slug: "sub", name: "Sub", color: "#22c55e",
                          parent_slug: "ia", full_path: "canal/ia/sub", asset_count: 0 }
                    ], {
                        selectedSlug: "canal",
                        onSelect: function (slug) { window.__treeClicked = slug; }
                    });
                    document.getElementById("label-mount").appendChild(tree);
                    const child = tree.querySelector('.label-tree-children [data-label-slug="ia"]');
                    const nested = child
                        ? child.querySelector('.label-tree-children [data-label-slug="sub"]')
                        : null;
                    const button = tree.querySelector('button[data-label-slug="ia"]');
                    if (button) { button.click(); }
                    return {
                        className: tree.className,
                        hasRoot: Boolean(tree.querySelector('[data-label-slug="canal"]')),
                        hasChild: Boolean(child),
                        hasNested: Boolean(nested),
                        hasSvg: tree.querySelectorAll("svg.ui-icon").length >= 3,
                        activeSlug: tree.querySelector(".label-tree-item.active")
                            ? tree.querySelector(".label-tree-item.active").dataset.labelSlug
                            : "",
                        clicked: window.__treeClicked
                    };
                }"""
            )
            assert tree_result == {
                "className": "label-tree",
                "hasRoot": True,
                "hasChild": True,
                "hasNested": True,
                "hasSvg": True,
                "activeSlug": "canal",
                "clicked": "ia",
            }

            page.evaluate(
                """() => {
                    window.__tagToggles = [];
                    window.fetch = async function () {
                        return new Response(JSON.stringify([
                            { tag: "ent:openai", count: 3, media_type: "video" },
                            { tag: "tema:ia", count: 2, media_type: "video" }
                        ]), { status: 200, headers: { "Content-Type": "application/json" } });
                    };
                    const panel = window.__BrollUI.createQuickTagPanel(
                        "video",
                        ["ent:openai"],
                        function (tag, active) {
                            window.__tagToggles.push([tag, active]);
                        }
                    );
                    document.getElementById("tag-mount").appendChild(panel);
                }"""
            )
            page.wait_for_selector(".tag-quick-panel .tag-quick-option")
            quick = page.evaluate(
                """() => {
                    const panel = document.querySelector(".tag-quick-panel");
                    return {
                        filters: Array.from(panel.querySelectorAll(".tag-quick-filter"))
                            .map(node => node.dataset.category),
                        options: Array.from(panel.querySelectorAll(".tag-quick-option"))
                            .map(node => ({
                                tag: node.dataset.tag,
                                active: node.classList.contains("active")
                            }))
                    };
                }"""
            )
            assert quick["filters"] == ["all", "ent", "tema"]
            assert {
                item["tag"]: item["active"] for item in quick["options"]
            } == {"ent:openai": True, "tema:ia": False}
            page.click('.tag-quick-option[data-tag="tema:ia"]')
            assert page.evaluate("window.__tagToggles") == [["tema:ia", True]]
            assert page.locator(
                '.tag-quick-option[data-tag="tema:ia"].active'
            ).count() == 1
            page.click('.tag-quick-filter[data-category="ent"]')
            remaining = page.eval_on_selector_all(
                ".tag-quick-option", "els => els.map(e => e.dataset.tag)"
            )
            assert remaining == ["ent:openai"]
        finally:
            browser.close()
