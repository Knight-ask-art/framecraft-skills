"""Knowledge, compatibility and license audit for the public Framecraft skills tree.

Uses only the Python 3 standard library plus PyYAML (already declared in
requirements.txt). Works against the public repository layout and can be
pointed at a snapshot with --root.

Checks:
  - all 28 expected public skill directories and SKILL.md entries exist;
  - YAML frontmatter parses and `name` matches the directory name;
  - agents/openai.yaml is complete (interface fields, $name default prompt,
    icon files exist, policy.products == [CHAT, CODEX],
    allow_implicit_invocation is true);
  - text files are UTF-8 without BOM and use LF line endings;
  - local Markdown relative links resolve to existing targets;
  - the existing skills/*/LICENSE and skills/*/SOURCES.md files are present;
  - per-skill line/reference statistics and potential cross-boundary rule
    hotspots (shot size, lighting, skin, surface texture, composition density,
    default-realism vocabulary). Hotspots are informational only, never errors.

CLI:
    python tools/audit_knowledge.py
    python tools/audit_knowledge.py --json --strict
Exit codes: 0 = clean for the selected mode, 1 = findings at/above mode
threshold, 2 = usage/IO error.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError as exc:  # pragma: no cover - dependency is declared in requirements.txt
    raise SystemExit("PyYAML is required: pip install -r requirements.txt") from exc


EXPECTED_SKILLS = (
    "action-choreography",
    "asset-bible",
    "character-and-commercial-sheets",
    "character-reference-gallery",
    "cinematic-sound",
    "clean-concept-lineart",
    "composition-and-blocking",
    "costume-design",
    "framecraft",
    "gpt-image-26-sunburst",
    "graphic-poster-and-typography",
    "happywan-video",
    "image-prompt-reverse",
    "kling-video",
    "lighting-design",
    "midjourney-v9",
    "nano-banana-3",
    "performance-and-acting",
    "realistic-human-skin",
    "realistic-photography",
    "script-development",
    "seedance-director",
    "set-and-environment-design",
    "storyboard-director",
    "stylized-art-direction",
    "tudou-single-h3",
    "video-prompt-reverse",
    "video-roughcut-qc",
    "visual-style-library",
)

EXPECTED_LICENSES = (
    "action-choreography",
    "asset-bible",
    "cinematic-sound",
    "image-prompt-reverse",
    "kling-video",
    "seedance-director",
    "video-prompt-reverse",
    "video-roughcut-qc",
    "visual-style-library",
)

EXPECTED_SOURCES = (
    "character-and-commercial-sheets",
    "character-reference-gallery",
    "cinematic-sound",
    "composition-and-blocking",
    "costume-design",
    "gpt-image-26-sunburst",
    "graphic-poster-and-typography",
    "happywan-video",
    "nano-banana-3",
    "performance-and-acting",
    "script-development",
    "seedance-director",
    "set-and-environment-design",
    "storyboard-director",
    "stylized-art-direction",
    "tudou-single-h3",
)

TEXT_SUFFIXES = {".md", ".yaml", ".yml", ".svg", ".py", ".json", ".txt"}
ROOT_DOCS = ("README.md", "AGENTS.md", "NOTICES.md", "CHANGELOG.md")
ROOT_REQUIRED = ("LICENSE", "NOTICES.md")

HOTSPOT_PATTERNS = {
    "shot_size": r"景别|特写|远景|全景|近景|中景|特近景|中近景|大远景|中远景",
    "lighting": r"布光|主光|辅光|轮廓光|逆光|侧光|顶光|底光|光比|色温|三点布光|打光|硬度光|柔光|硬光|光源",
    "skin": r"肤质|毛孔|皮肤纹理|皮肤质感|痘印|磨皮|去胶|塑料感|皮肤瑕疵|肤龄",
    "surface_texture": r"质感|颗粒|磨损|做旧|划痕|包浆|材质纹理|油光|旧墙|水渍|锈迹|泛黄",
    "composition_density": r"构图密度|三分法|黄金分割|留白|负空间|对称构图|拥挤|前景遮挡|前中后景|画面填满|视觉重心|空荡|空壳",
    "realism_default": (
        r"电影感|现实主义|生活流|克制|压抑|疲惫|旧墙|胶片|35mm|平淡均质|平均化|一半|半途|中断|"
        r"未完成|瞬间|微表情|侧逆光|暖橙|冷蓝|青橙"
    ),
}
COMPILED_HOTSPOTS = {
    name: re.compile(pattern) for name, pattern in HOTSPOT_PATTERNS.items()
}

LINK_RE = re.compile(r"\]\(([^)\n]+)\)")
EXTERNAL_RE = re.compile(r"^(?:https?:|mailto:)", re.IGNORECASE)


def _finding(severity, code, path, message):
    return {
        "severity": severity,
        "code": code,
        "path": path,
        "message": message,
    }


def _rel(path, root):
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _iter_skill_files(skill_dir):
    for path in sorted(skill_dir.rglob("*")):
        if not path.is_file():
            continue
        if "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        yield path


def _read_text(path, findings=None, root=None):
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        if findings is not None:
            findings.append(
                _finding("error", "ENCODING_BOM", _rel(path, root), "文件带 UTF-8 BOM。")
            )
    if b"\r" in raw:
        if findings is not None:
            findings.append(
                _finding("error", "ENCODING_CRLF", _rel(path, root), "文件包含 CR/CRLF 换行，需统一为 LF。")
            )
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        if findings is not None:
            findings.append(
                _finding("error", "ENCODING_UTF8_INVALID", _rel(path, root), f"UTF-8 解码失败：{exc}")
            )
        return raw.decode("utf-8", errors="replace")
    if text.startswith("\ufeff"):
        text = text.lstrip("\ufeff")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _parse_frontmatter(text):
    if not text.startswith("---\n"):
        return None, "SKILL.md 必须从 '---' YAML frontmatter 开始"
    parts = text.split("---", 2)
    if len(parts) < 3:
        return None, "SKILL.md frontmatter 未闭合"
    try:
        header = yaml.safe_load(parts[1])
    except yaml.YAMLError as exc:
        return None, f"frontmatter YAML 解析失败：{exc}"
    if not isinstance(header, dict):
        return None, "frontmatter 必须是映射"
    return header, None


def _check_openai_yaml(skill_dir, name, findings, root):
    path = skill_dir / "agents" / "openai.yaml"
    rel = _rel(path, root)
    if not path.is_file():
        findings.append(
            _finding("error", "OPENAI_YAML_MISSING", rel, f"{name} 缺少 agents/openai.yaml。")
        )
        return
    text = _read_text(path, findings, root)
    try:
        meta = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        findings.append(
            _finding("error", "OPENAI_YAML_INVALID", rel, f"YAML 解析失败：{exc}")
        )
        return
    if not isinstance(meta, dict):
        findings.append(
            _finding("error", "OPENAI_YAML_INCOMPLETE", rel, "agents/openai.yaml 顶层必须是映射。")
        )
        return
    interface = meta.get("interface")
    if not isinstance(interface, dict):
        findings.append(
            _finding("error", "OPENAI_YAML_INCOMPLETE", rel, "缺少 interface 映射。")
        )
        interface = {}
    for key in ("display_name", "short_description", "default_prompt", "icon_small", "icon_large"):
        value = interface.get(key)
        if not isinstance(value, str) or not value.strip():
            findings.append(
                _finding(
                    "error",
                    "OPENAI_YAML_INCOMPLETE",
                    rel,
                    f"interface.{key} 缺失或为空。",
                )
            )
    default_prompt = interface.get("default_prompt")
    if isinstance(default_prompt, str) and ("$" + name) not in default_prompt:
        findings.append(
            _finding(
                "error",
                "OPENAI_YAML_INCOMPLETE",
                rel,
                f"interface.default_prompt 必须包含 ${name}。",
            )
        )
    for key in ("icon_small", "icon_large"):
        icon = interface.get(key)
        if isinstance(icon, str) and icon.strip():
            icon_path = skill_dir / icon
            if not icon_path.is_file():
                findings.append(
                    _finding(
                        "error",
                        "OPENAI_YAML_INCOMPLETE",
                        rel,
                        f"interface.{key} 指向不存在的文件：{icon}",
                    )
                )
    policy = meta.get("policy")
    if not isinstance(policy, dict):
        findings.append(
            _finding("error", "OPENAI_YAML_INCOMPLETE", rel, "缺少 policy 映射。")
        )
    else:
        if set(policy) != {"products", "allow_implicit_invocation"}:
            findings.append(
                _finding(
                    "error",
                    "OPENAI_YAML_INCOMPLETE",
                    rel,
                    "policy 必须且只能包含 products 与 allow_implicit_invocation。",
                )
            )
        products = policy.get("products")
        if not isinstance(products, list) or sorted(map(str, products)) != ["CHAT", "CODEX"]:
            findings.append(
                _finding(
                    "error",
                    "OPENAI_YAML_INCOMPLETE",
                    rel,
                    "policy.products 必须包含 CHAT 与 CODEX。",
                )
            )
        if policy.get("allow_implicit_invocation") is not True:
            findings.append(
                _finding(
                    "error",
                    "OPENAI_YAML_INCOMPLETE",
                    rel,
                    "policy.allow_implicit_invocation 必须为 true。",
                )
            )


def _skill_stats(skill_dir, name):
    skill_md = skill_dir / "SKILL.md"
    skill_text = skill_md.read_text(encoding="utf-8", errors="replace") if skill_md.is_file() else ""
    skill_lines = len(skill_text.splitlines())
    ref_dir = skill_dir / "references"
    reference_files = []
    if ref_dir.is_dir():
        reference_files = [
            path
            for path in sorted(ref_dir.rglob("*"))
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
        ]
    reference_md = [path for path in reference_files if path.suffix.lower() == ".md"]
    knowledge_docs = []
    if skill_md.is_file():
        knowledge_docs.append(skill_md)
    knowledge_docs.extend(reference_md)

    hotspot_counts = {category: 0 for category in COMPILED_HOTSPOTS}
    markdown_lines = 0
    for doc in knowledge_docs:
        try:
            text = doc.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        lines = text.splitlines()
        markdown_lines += len(lines)
        for line in lines:
            for category, pattern in COMPILED_HOTSPOTS.items():
                if pattern.search(line):
                    hotspot_counts[category] += 1
    hotspot_counts = {key: value for key, value in hotspot_counts.items() if value}
    all_files = list(_iter_skill_files(skill_dir)) if skill_dir.is_dir() else []
    return {
        "name": name,
        "present": skill_dir.is_dir(),
        "skill_lines": skill_lines,
        "reference_count": len(reference_files),
        "reference_markdown_count": len(reference_md),
        "total_files": len(all_files),
        "markdown_lines": markdown_lines,
        "has_license": (skill_dir / "LICENSE").is_file(),
        "has_sources": (skill_dir / "SOURCES.md").is_file(),
        "has_openai_yaml": (skill_dir / "agents" / "openai.yaml").is_file(),
        "has_icon": (skill_dir / "assets" / "icon.svg").is_file(),
        "hotspot_counts": dict(sorted(hotspot_counts.items())),
        "hotspot_total": sum(hotspot_counts.values()),
    }


def audit(root=None):
    """Run the full audit and return a JSON-serializable report dict."""
    root = Path(root).resolve() if root is not None else Path(__file__).resolve().parents[1]
    skills_dir = root / "skills"
    findings = []
    skill_reports = []

    if not skills_dir.is_dir():
        findings.append(
            _finding("error", "SKILLS_DIR_MISSING", _rel(skills_dir, root), "缺少 skills/ 目录。")
        )
        found_names = []
    else:
        found_names = sorted(
            path.name for path in skills_dir.iterdir() if path.is_dir() and not path.name.startswith(".")
        )

    for name in EXPECTED_SKILLS:
        skill_dir = skills_dir / name
        if not skill_dir.is_dir():
            findings.append(
                _finding("error", "SKILL_MISSING", _rel(skill_dir, root), f"缺少公开技能目录 {name}。")
            )
            skill_reports.append(
                {
                    "name": name,
                    "present": False,
                    "skill_lines": 0,
                    "reference_count": 0,
                    "reference_markdown_count": 0,
                    "total_files": 0,
                    "markdown_lines": 0,
                    "has_license": False,
                    "has_sources": False,
                    "has_openai_yaml": False,
                    "has_icon": False,
                    "hotspot_counts": {},
                    "hotspot_total": 0,
                }
            )
            continue

        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            findings.append(
                _finding("error", "SKILL_MISSING", _rel(skill_md, root), f"{name} 缺少 SKILL.md。")
            )
        else:
            text = _read_text(skill_md, findings, root)
            header, error = _parse_frontmatter(text)
            rel = _rel(skill_md, root)
            if error:
                findings.append(
                    _finding("error", "FRONTMATTER_INVALID", rel, error)
                )
            else:
                declared_name = header.get("name")
                if not isinstance(declared_name, str) or not declared_name.strip():
                    findings.append(
                        _finding("error", "FRONTMATTER_INVALID", rel, "frontmatter 缺少 name。")
                    )
                elif declared_name != name:
                    findings.append(
                        _finding(
                            "error",
                            "FRONTMATTER_NAME_MISMATCH",
                            rel,
                            f"frontmatter name={declared_name!r} 与目录名 {name!r} 不一致。",
                        )
                    )
                description = header.get("description")
                if not isinstance(description, str) or not description.strip():
                    findings.append(
                        _finding(
                            "warning",
                            "FRONTMATTER_DESCRIPTION_MISSING",
                            rel,
                            "frontmatter 缺少 description。",
                        )
                    )

        _check_openai_yaml(skill_dir, name, findings, root)
        skill_reports.append(_skill_stats(skill_dir, name))

    for extra in sorted(set(found_names) - set(EXPECTED_SKILLS)):
        extra_md = skills_dir / extra / "SKILL.md"
        if extra_md.is_file():
            findings.append(
                _finding(
                    "warning",
                    "SKILL_UNEXPECTED",
                    _rel(extra_md, root),
                    f"发现未列入 {len(EXPECTED_SKILLS)} 个公开契约的额外技能目录：{extra}。",
                )
            )

    for name in EXPECTED_LICENSES:
        path = skills_dir / name / "LICENSE"
        if not path.is_file():
            findings.append(
                _finding("error", "LICENSE_MISSING", _rel(path, root), f"{name} 缺少既有 LICENSE。")
            )
    for name in EXPECTED_SOURCES:
        path = skills_dir / name / "SOURCES.md"
        if not path.is_file():
            findings.append(
                _finding("error", "SOURCES_MISSING", _rel(path, root), f"{name} 缺少既有 SOURCES.md。")
            )
    for doc_name in ROOT_REQUIRED:
        path = root / doc_name
        if not path.is_file():
            code = "ROOT_LICENSE_MISSING" if doc_name == "LICENSE" else "ROOT_NOTICES_MISSING"
            findings.append(
                _finding("error", code, _rel(path, root), f"仓库根目录缺少 {doc_name}。")
            )

    # Encoding / line-ending scan for root docs and all skill text files.
    text_files = []
    for doc_name in (*ROOT_DOCS, *ROOT_REQUIRED):
        path = root / doc_name
        if path.is_file() and path not in text_files:
            text_files.append(path)
    if skills_dir.is_dir():
        for path in sorted(skills_dir.rglob("*")):
            if (
                path.is_file()
                and path.suffix.lower() in TEXT_SUFFIXES
                and "__pycache__" not in path.parts
                and path.suffix != ".pyc"
            ):
                text_files.append(path)
    for path in text_files:
        _read_text(path, findings, root)

    # Local Markdown relative link check across all Markdown files.
    markdown_files = []
    for path in sorted(root.rglob("*.md")):
        if not path.is_file():
            continue
        if ".git" in path.parts or "__pycache__" in path.parts:
            continue
        markdown_files.append(path)
    for doc in markdown_files:
        try:
            text = doc.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel_doc = _rel(doc, root)
        for raw_url in LINK_RE.findall(text):
            link = raw_url.strip().split("#", 1)[0].strip()
            if not link or EXTERNAL_RE.match(link):
                continue
            target = doc.parent / link
            if not target.exists():
                findings.append(
                    _finding(
                        "error",
                        "LOCAL_LINK_BROKEN",
                        rel_doc,
                        f"本地 Markdown 相对链接目标不存在：{raw_url}",
                    )
                )

    errors = [item for item in findings if item["severity"] == "error"]
    warnings = [item for item in findings if item["severity"] == "warning"]
    ok = not errors
    strict_ok = not errors and not warnings
    return {
        "root": str(root),
        "ok": ok,
        "strict_ok": strict_ok,
        "expected_skill_count": len(EXPECTED_SKILLS),
        "skill_count": sum(1 for item in skill_reports if item.get("present") is True),
        "skills": skill_reports,
        "findings": findings,
        "errors": errors,
        "warnings": warnings,
        "summary": {
            "errors": len(errors),
            "warnings": len(warnings),
            "findings": len(findings),
        },
    }


def _configure_stdout():
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass


def main(argv=None):
    _configure_stdout()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", action="store_true", help="Print JSON report")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings (including unexpected skill dirs or missing descriptions) as failure",
    )
    parser.add_argument("--root", metavar="DIR", help="Repository root to audit (default: this checkout)")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve() if args.root else None
    if root is not None and not root.is_dir():
        parser.error(f"--root directory does not exist: {args.root}")
    report = audit(root)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        status = "OK" if report["strict_ok"] else ("WARN" if report["ok"] else "FAIL")
        print(
            f"{status}: skills={report['skill_count']}/{report['expected_skill_count']} "
            f"findings={report['summary']['findings']} "
            f"errors={report['summary']['errors']} warnings={report['summary']['warnings']}"
        )
        for item in report["findings"]:
            label = "ERROR" if item["severity"] == "error" else "WARNING"
            print(f"{label} [{item['code']}] {item['path']}: {item['message']}")
        for skill in report["skills"]:
            hotspots = ",".join(
                f"{key}={value}" for key, value in skill.get("hotspot_counts", {}).items()
            )
            print(
                f"  {skill['name']}: lines={skill['skill_lines']} "
                f"refs={skill['reference_count']} hotspots={hotspots or '-'}"
            )
    if args.strict:
        return 0 if report["strict_ok"] else 1
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
