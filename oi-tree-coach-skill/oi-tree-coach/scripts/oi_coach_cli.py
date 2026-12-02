#!/usr/bin/env python3
"""OI Tree Coach CLI v2.0 — sync, audit, package, lookup, and flashcard/quiz drill utility.

Uses Python 3 standard library only (zero third-party dependencies, zero network calls).
All subcommands write structured JSON reports via --output and print concise status lines.
"""

import argparse
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path
from typing import Any


SOLUTION_SUFFIX = "精解与多解法思维拆解.md"
LINK_PREFIX_RE = re.compile(r"file:///d:/信奥C\+\+通法笔记/([^)\s]+)")
CPP_BLOCK_RE = re.compile(r"```cpp\s*\r?\n([\s\S]*?)```", re.MULTILINE)
PROBLEM_HEADING_RE = re.compile(
    r"^##\s*第\s*(\d+)\s*题[：:]\s*(?:洛谷\s*)?\**`?([BP]\d{4,5})`?\**\s*(.+?)\s*$",
    re.MULTILINE,
)
TABLE_ROW_RE = re.compile(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|")
PROBLEM_ID_RE = re.compile(r"\b([BP]\d{4,5})\b")
FRONTMATTER_RE = re.compile(r"^---\r?\n([\s\S]*?)\r?\n---")


def write_json(data: Any, output_path: Path) -> None:
  """Serialize JSON data to output_path with UTF-8 encoding."""
  try:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
      json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Success! Report written to: {output_path}")
  except (OSError, TypeError) as exc:
    print(f"Error writing JSON output {output_path}: {exc}", file=sys.stderr)
    sys.exit(1)


def classify_file(filename: str) -> str:
  """Classify a top-level Markdown note into 'core', 'trees', or 'solutions'."""
  if filename.endswith(SOLUTION_SUFFIX):
    return "solutions"
  if re.match(r"^树\d+_.*树状拆解笔记\.md$", filename):
    return "trees"
  if re.match(r"^\d{2}_.*\.md$", filename) and not filename.startswith("00_"):
    return "trees"
  return "core"


def module_key_from_filename(filename: str) -> str:
  """Extract normalized module ID such as '树01' or '热身01'."""
  m_tree = re.match(r"^(树\d+)_", filename)
  if m_tree:
    return m_tree.group(1)
  m_num = re.match(r"^(\d{2})_", filename)
  if m_num:
    return f"热身{m_num.group(1)}"
  return Path(filename).stem


def rewrite_links(text: str, current_bucket: str, file_bucket_map: dict[str, str]) -> str:
  """Rewrite local Windows file:/// links into portable relative skill paths."""

  def _replace(match: re.Match[str]) -> str:
    target_name = match.group(1)
    target_bucket = file_bucket_map.get(target_name)
    if not target_bucket:
      return match.group(0)
    if target_bucket == current_bucket:
      return f"./{target_name}"
    return f"../{target_bucket}/{target_name}"

  return LINK_PREFIX_RE.sub(_replace, text)


def parse_problems_from_solution(
    sol_text: str, module_id: str, tree_rel: str, sol_rel: str
) -> list[dict[str, Any]]:
  """Parse all structured problems with exact 1-based line ranges and concise briefs."""
  lines = sol_text.splitlines()
  total_lines = len(lines)
  stage_by_pid: dict[str, tuple[str, str]] = {}
  in_toc = False
  for line in lines:
    if line.startswith("## 目录"):
      in_toc = True
      continue
    if in_toc and line.startswith("## ") and not line.startswith("## 目录"):
      break
    if in_toc and line.startswith("|"):
      m = TABLE_ROW_RE.match(line)
      if not m:
        continue
      col1, col2, col3 = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
      if col1.startswith(":---") or col1.startswith("---") or "题号" in col2:
        continue
      pid_m = PROBLEM_ID_RE.search(col2)
      if pid_m:
        pid = pid_m.group(1)
        stage_by_pid[pid] = (col1.replace("**", "").strip(), col3.replace("**", "").strip())

  # Locate exact 1-based line indices of all "## 第 X 题：" headings and trailing "## " sections
  heading_entries: list[tuple[int, int, str, str, str]] = []
  section_starts: list[int] = []
  for idx_0, line in enumerate(lines):
    line_no = idx_0 + 1
    if line.startswith("## "):
      section_starts.append(line_no)
    m = PROBLEM_HEADING_RE.match(line)
    if m:
      order = int(m.group(1))
      pid = m.group(2)
      rest = re.sub(r"（[^）]*）\s*$", "", m.group(3).strip()).replace("**", "").strip()
      heading_entries.append((line_no, order, pid, rest, line))

  problems: list[dict[str, Any]] = []
  seen: set[str] = set()
  for pos, (start_line, order, pid, rest, raw_heading) in enumerate(heading_entries):
    if pid in seen:
      continue
    seen.add(pid)
    # Find next "## " section after start_line to determine exact inclusive end_line
    next_sec = total_lines + 1
    for sec_ln in section_starts:
      if sec_ln > start_line:
        next_sec = sec_ln
        break
    end_line = next_sec - 1
    while end_line > start_line and lines[end_line - 1].strip() in ("", "---"):
      end_line -= 1

    # Extract concise "> **题意**：..." brief within first 10 lines of the problem section
    brief = ""
    for ln in range(start_line, min(end_line, start_line + 10)):
      text_ln = lines[ln].strip()
      if "**题意**" in text_ln:
        brief = re.sub(r"^>\s*\*\*题意\*\*[：:]\s*", "", text_ln).strip()
        break

    stage, role = stage_by_pid.get(pid, (f"第 {order} 题", ""))
    is_root = ("树根" in role) or ("树根" in raw_heading)
    problems.append(
        {
            "problem_id": pid,
            "title": rest,
            "module_id": module_id,
            "order": order,
            "stage": stage,
            "role": role,
            "is_root": is_root,
            "brief": brief,
            "tree_file": tree_rel,
            "solution_file": sol_rel,
            "solution_lines": [start_line, end_line],
        }
    )
  return problems


def cmd_sync(args: argparse.Namespace) -> dict[str, Any]:
  """Sync source notes into references/{core,trees,solutions} and build index.json."""
  source_dir = Path(args.source).resolve()
  skill_dir = Path(args.skill_dir).resolve()
  if not source_dir.is_dir():
    print(f"Error: source directory does not exist: {source_dir}", file=sys.stderr)
    sys.exit(1)

  md_files = sorted(
      [
          p
          for p in source_dir.iterdir()
          if p.is_file() and p.suffix.lower() == ".md" and p.name.lower() != "readme.md"
      ]
  )
  if not md_files:
    print(f"Error: no top-level .md files found in {source_dir}", file=sys.stderr)
    sys.exit(1)

  file_bucket_map = {p.name: classify_file(p.name) for p in md_files}
  refs_dir = skill_dir / "references"
  for sub in ("core", "trees", "solutions"):
    target_sub = refs_dir / sub
    if target_sub.exists():
      shutil.rmtree(target_sub)
    target_sub.mkdir(parents=True, exist_ok=True)

  copied_counts = {"core": 0, "trees": 0, "solutions": 0}
  core_files: list[dict[str, str]] = []
  trees_by_mod: dict[str, str] = {}
  sols_by_mod: dict[str, str] = {}
  sol_texts: dict[str, str] = {}
  tree_titles: dict[str, str] = {}

  for src_path in md_files:
    bucket = file_bucket_map[src_path.name]
    try:
      raw_text = src_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
      print(f"Error reading {src_path}: {exc}", file=sys.stderr)
      sys.exit(1)

    rewritten = rewrite_links(raw_text, bucket, file_bucket_map)
    dest_path = refs_dir / bucket / src_path.name
    dest_path.write_text(rewritten, encoding="utf-8")
    copied_counts[bucket] += 1

    first_heading = ""
    for line in rewritten.splitlines():
      if line.startswith("# "):
        first_heading = line[2:].strip()
        break

    rel_path = f"references/{bucket}/{src_path.name}"
    if bucket == "core":
      core_files.append({"filename": src_path.name, "title": first_heading, "path": rel_path})
    elif bucket == "trees":
      mod_id = module_key_from_filename(src_path.name)
      trees_by_mod[mod_id] = rel_path
      tree_titles[mod_id] = first_heading
    elif bucket == "solutions":
      mod_id = module_key_from_filename(src_path.name)
      sols_by_mod[mod_id] = rel_path
      sol_texts[mod_id] = rewritten

  all_mod_ids = sorted(
      set(trees_by_mod.keys()) | set(sols_by_mod.keys()),
      key=lambda k: (0 if k.startswith("热身") else 1, k),
  )

  modules: list[dict[str, Any]] = []
  all_problems: list[dict[str, Any]] = []
  for mod_id in all_mod_ids:
    tree_rel = trees_by_mod.get(mod_id, "")
    sol_rel = sols_by_mod.get(mod_id, "")
    mod_problems: list[dict[str, Any]] = []
    if mod_id in sol_texts:
      mod_problems = parse_problems_from_solution(sol_texts[mod_id], mod_id, tree_rel, sol_rel)
      all_problems.extend(mod_problems)

    modules.append(
        {
            "module_id": mod_id,
            "title": tree_titles.get(mod_id, mod_id),
            "tree_file": tree_rel,
            "solution_file": sol_rel,
            "problem_count": len(mod_problems),
            "root_problems": [p["problem_id"] for p in mod_problems if p["is_root"]],
            "problem_ids": [p["problem_id"] for p in mod_problems],
        }
    )

  flashcard_count = 0
  fc_path = refs_dir / "flashcards.json"
  if fc_path.is_file():
    flashcard_count = len(json.loads(fc_path.read_text(encoding="utf-8")).get("cards", []))

  quiz_count = 0
  qz_path = refs_dir / "quizzes.json"
  if qz_path.is_file():
    quiz_count = len(json.loads(qz_path.read_text(encoding="utf-8")).get("quizzes", []))

  index_data = {
      "schema_version": "2.1",
      "skill_name": "oi-tree-coach",
      "anti_spoiler_rule": "Never read references/solutions/* until user explicitly sends 过关/解锁; when unlocked, read ONLY solution_lines [start, end] to save context.",
      "summary": {
          "core_count": copied_counts["core"],
          "tree_count": copied_counts["trees"],
          "solution_count": copied_counts["solutions"],
          "module_count": len(modules),
          "problem_count": len(all_problems),
          "flashcard_count": flashcard_count,
          "quiz_count": quiz_count,
      },
      "active_recall_files": {
          "flashcards": "references/flashcards.json",
          "quizzes": "references/quizzes.json",
      },
      "core_files": core_files,
      "modules": modules,
      "problems": all_problems,
  }

  index_path = refs_dir / "index.json"
  with index_path.open("w", encoding="utf-8") as f:
    json.dump(index_data, f, ensure_ascii=False, indent=2)

  return {
      "command": "sync",
      "source_dir": str(source_dir),
      "skill_dir": str(skill_dir),
      "index_path": str(index_path),
      "summary": index_data["summary"],
  }


def strip_cpp_comments(code: str) -> str:
  """Remove C++ // and /* */ comments to prevent false positives in static checks."""
  no_block = re.sub(r"/\*[\s\S]*?\*/", "", code)
  return re.sub(r"//.*", "", no_block)


def validate_active_recall_files(
    refs_dir: Path, valid_modules: set[str], errors: list[dict[str, str]]
) -> tuple[int, int]:
  """Validate references/flashcards.json and references/quizzes.json schemas."""
  fc_count = 0
  qz_count = 0

  fc_path = refs_dir / "flashcards.json"
  if not fc_path.is_file():
    errors.append({"type": "missing_file", "file": "references/flashcards.json", "detail": "flashcards.json not found"})
  else:
    try:
      data = json.loads(fc_path.read_text(encoding="utf-8"))
      cards = data.get("cards", [])
      seen_ids: set[str] = set()
      for c in cards:
        cid = c.get("id", "")
        if not cid or cid in seen_ids:
          errors.append({"type": "flashcard_schema", "file": "references/flashcards.json", "detail": f"Invalid or duplicate card id: {cid}"})
        seen_ids.add(cid)
        if c.get("module") not in valid_modules:
          errors.append({"type": "flashcard_schema", "file": "references/flashcards.json", "detail": f"Unknown module '{c.get('module')}' on {cid}"})
        if not c.get("front") or not c.get("back"):
          errors.append({"type": "flashcard_schema", "file": "references/flashcards.json", "detail": f"Empty front/back on {cid}"})
      fc_count = len(cards)
    except (OSError, json.JSONDecodeError) as exc:
      errors.append({"type": "json_error", "file": "references/flashcards.json", "detail": str(exc)})

  qz_path = refs_dir / "quizzes.json"
  if not qz_path.is_file():
    errors.append({"type": "missing_file", "file": "references/quizzes.json", "detail": "quizzes.json not found"})
  else:
    try:
      data = json.loads(qz_path.read_text(encoding="utf-8"))
      quizzes = data.get("quizzes", [])
      seen_ids = set()
      for q in quizzes:
        qid = q.get("id", "")
        if not qid or qid in seen_ids:
          errors.append({"type": "quiz_schema", "file": "references/quizzes.json", "detail": f"Invalid or duplicate quiz id: {qid}"})
        seen_ids.add(qid)
        if q.get("module") not in valid_modules:
          errors.append({"type": "quiz_schema", "file": "references/quizzes.json", "detail": f"Unknown module '{q.get('module')}' on {qid}"})
        opts = q.get("options", [])
        if not q.get("question") or len(opts) < 2 or q.get("answer") not in ("A", "B", "C", "D") or not q.get("explanation"):
          errors.append({"type": "quiz_schema", "file": "references/quizzes.json", "detail": f"Incomplete quiz fields on {qid}"})
      qz_count = len(quizzes)
    except (OSError, json.JSONDecodeError) as exc:
      errors.append({"type": "json_error", "file": "references/quizzes.json", "detail": str(exc)})

  return fc_count, qz_count


def cmd_audit(args: argparse.Namespace) -> dict[str, Any]:
  """Audit SKILL.md metadata, tree/solution pairing, JSON recall banks, links, and C++ OI redlines."""
  skill_dir = Path(args.skill_dir).resolve()
  skill_md = skill_dir / "SKILL.md"
  refs_dir = skill_dir / "references"
  index_path = refs_dir / "index.json"

  errors: list[dict[str, str]] = []
  warnings: list[dict[str, str]] = []

  if not skill_md.is_file():
    errors.append({"type": "missing_file", "file": "SKILL.md", "detail": "SKILL.md not found"})
  else:
    text = skill_md.read_text(encoding="utf-8")
    fm = FRONTMATTER_RE.match(text)
    if not fm:
      errors.append({"type": "frontmatter", "file": "SKILL.md", "detail": "Missing YAML frontmatter"})
    else:
      fm_body = fm.group(1)
      m_name = re.search(r"^name:\s*(.+)$", fm_body, re.MULTILINE)
      if not m_name:
        errors.append({"type": "frontmatter", "file": "SKILL.md", "detail": "Missing name field"})
      else:
        name_val = m_name.group(1).strip()
        if not re.match(r"^[a-z0-9-]{1,64}$", name_val):
          errors.append({"type": "frontmatter", "file": "SKILL.md", "detail": f"Invalid skill name: {name_val}"})
      m_desc = re.search(r"description:\s*>-\r?\n([\s\S]+)$", fm_body)
      if not m_desc:
        errors.append({"type": "frontmatter", "file": "SKILL.md", "detail": "Missing description field"})
      else:
        desc_flat = " ".join(line.strip() for line in m_desc.group(1).splitlines())
        if len(desc_flat) > 1024:
          errors.append({"type": "frontmatter", "file": "SKILL.md", "detail": f"Description exceeds 1024 chars ({len(desc_flat)})"})

  valid_modules = {"S1", "NOI2025", "初赛"}
  if not index_path.is_file():
    errors.append({"type": "missing_file", "file": "references/index.json", "detail": "Run sync before audit"})
  else:
    idx = json.loads(index_path.read_text(encoding="utf-8"))
    for mod in idx.get("modules", []):
      valid_modules.add(mod.get("module_id", ""))
      if not mod.get("tree_file") or not mod.get("solution_file"):
        errors.append(
            {
                "type": "unpaired_module",
                "file": mod.get("module_id", "unknown"),
                "detail": f"Missing paired file: tree={mod.get('tree_file')}, sol={mod.get('solution_file')}",
            }
        )

  fc_count, qz_count = validate_active_recall_files(refs_dir, valid_modules, errors)

  cpp_blocks_scanned = 0
  md_files_scanned = 0
  rel_link_re = re.compile(r"\]\((\./[^)\s]+|\.\./[^)\s]+)\)")

  for md_file in sorted(refs_dir.rglob("*.md")):
    md_files_scanned += 1
    rel_file = md_file.relative_to(skill_dir).as_posix()
    content = md_file.read_text(encoding="utf-8")

    if "file:///d:/信奥C++通法笔记/" in content:
      errors.append(
          {
              "type": "unrewritten_windows_link",
              "file": rel_file,
              "detail": "Found local Windows file:/// link inside portable skill reference",
          }
      )

    for lm in rel_link_re.finditer(content):
      target_rel = lm.group(1).split("#")[0]
      resolved = (md_file.parent / target_rel).resolve()
      if not resolved.exists():
        errors.append(
            {
                "type": "broken_link",
                "file": rel_file,
                "detail": f"Broken relative link: {target_rel}",
            }
        )

    for idx_blk, bm in enumerate(CPP_BLOCK_RE.finditer(content), start=1):
      cpp_blocks_scanned += 1
      cleaned = strip_cpp_comments(bm.group(1))
      if "sync_with_stdio" in cleaned and re.search(r"\b(scanf|printf|getchar|puts)\s*\(", cleaned):
        errors.append(
            {
                "type": "mixed_io_redline",
                "file": rel_file,
                "detail": f"C++ block #{idx_blk} mixes sync_with_stdio with C stdio (scanf/printf/getchar/puts)",
            }
        )
      for cmp_m in re.finditer(
          r"bool\s+(?:cmp\w*|operator\s*<)\s*\([^)]*\)\s*(?:const\s*)?\{([\s\S]*?)\}", cleaned
      ):
        body = cmp_m.group(1)
        if re.search(r"return\s+[^;]*(?:<=|>=)", body):
          errors.append(
              {
                  "type": "non_strict_weak_ordering",
                  "file": rel_file,
                  "detail": f"C++ block #{idx_blk} comparator uses <= or >= in return statement",
              }
          )

  return {
      "command": "audit",
      "skill_dir": str(skill_dir),
      "status": "pass" if not errors else "fail",
      "md_files_scanned": md_files_scanned,
      "cpp_blocks_scanned": cpp_blocks_scanned,
      "flashcards_validated": fc_count,
      "quizzes_validated": qz_count,
      "error_count": len(errors),
      "warning_count": len(warnings),
      "errors": errors,
      "warnings": warnings,
  }


def cmd_package(args: argparse.Namespace) -> dict[str, Any]:
  """Build portable POSIX-path .zip archive and optionally mirror to global skill dir."""
  skill_dir = Path(args.skill_dir).resolve()
  zip_path = Path(args.zip_path).resolve()

  required = [
      skill_dir / "SKILL.md",
      skill_dir / "references" / "index.json",
      skill_dir / "references" / "flashcards.json",
      skill_dir / "references" / "quizzes.json",
      skill_dir / "scripts" / "oi_coach_cli.py",
  ]
  for req in required:
    if not req.is_file():
      print(f"Error: required file missing before packaging: {req}", file=sys.stderr)
      sys.exit(1)

  skill_root_name = skill_dir.name
  zip_path.parent.mkdir(parents=True, exist_ok=True)
  archived_files: list[str] = []

  with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
    for item in sorted(skill_dir.rglob("*")):
      if not item.is_file():
        continue
      rel_parts = item.relative_to(skill_dir).parts
      if "__pycache__" in rel_parts or item.suffix == ".pyc" or item.name == ".DS_Store":
        continue
      arcname = "/".join((skill_root_name,) + rel_parts)
      zf.write(item, arcname=arcname)
      archived_files.append(arcname)

  global_status = None
  if args.global_dir:
    global_dir = Path(args.global_dir).resolve()
    try:
      if global_dir.exists():
        shutil.rmtree(global_dir)
      shutil.copytree(
          skill_dir,
          global_dir,
          ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"),
      )
      global_status = {"installed": True, "path": str(global_dir)}
    except OSError as exc:
      print(f"Error mirroring to global directory {global_dir}: {exc}", file=sys.stderr)
      sys.exit(1)

  return {
      "command": "package",
      "skill_dir": str(skill_dir),
      "zip_path": str(zip_path),
      "zip_size_bytes": zip_path.stat().st_size,
      "file_count": len(archived_files),
      "global_install": global_status,
      "archived_files": archived_files,
  }


def cmd_lookup(args: argparse.Namespace) -> dict[str, Any]:
  """Anti-spoiler lookup over references/index.json."""
  index_path = Path(args.index).resolve()
  if not index_path.is_file():
    print(f"Error: index file not found: {index_path}", file=sys.stderr)
    sys.exit(1)

  idx = json.loads(index_path.read_text(encoding="utf-8"))
  q = args.query.strip().lower()
  limit = args.limit
  include_sol = args.include_solutions

  shorthand_m = re.match(r"^(树\d+|热身\d+)[-—](\d+)$", args.query.strip())
  matched_modules: list[dict[str, Any]] = []
  matched_problems: list[dict[str, Any]] = []

  if shorthand_m:
    target_mod, target_stage = shorthand_m.group(1), shorthand_m.group(2)
    for p in idx.get("problems", []):
      if p["module_id"] == target_mod and (f"第 {target_stage} 关" in p["stage"] or p["order"] == int(target_stage)):
        entry = dict(p)
        if not include_sol:
          entry.pop("solution_file", None)
          entry.pop("solution_lines", None)
          entry["solutions_locked"] = True
        matched_problems.append(entry)
  else:
    for m in idx.get("modules", []):
      hay = f"{m['module_id']} {m['title']} {' '.join(m['problem_ids'])}".lower()
      if q in hay:
        entry = dict(m)
        if not include_sol:
          entry.pop("solution_file", None)
          entry["solutions_locked"] = True
        matched_modules.append(entry)

    for p in idx.get("problems", []):
      hay = f"{p['problem_id']} {p['title']} {p['module_id']} {p['stage']} {p['role']}".lower()
      if q in hay:
        entry = dict(p)
        if not include_sol:
          entry.pop("solution_file", None)
          entry.pop("solution_lines", None)
          entry["solutions_locked"] = True
        matched_problems.append(entry)

  return {
      "command": "lookup",
      "query": args.query,
      "include_solutions": include_sol,
      "limit": limit,
      "modules": matched_modules[:limit],
      "problems": matched_problems[:limit],
  }


def cmd_drill(args: argparse.Namespace) -> dict[str, Any]:
  """Select flashcards or micro-quizzes by module with optional answer hiding."""
  refs_dir = Path(args.refs_dir).resolve()
  drill_type = args.type
  mod_filter = args.module.strip()
  limit = args.limit
  hide = args.hide_answers

  if drill_type == "flashcards":
    src = refs_dir / "flashcards.json"
    if not src.is_file():
      print(f"Error: {src} not found", file=sys.stderr)
      sys.exit(1)
    items = json.loads(src.read_text(encoding="utf-8")).get("cards", [])
  else:
    src = refs_dir / "quizzes.json"
    if not src.is_file():
      print(f"Error: {src} not found", file=sys.stderr)
      sys.exit(1)
    items = json.loads(src.read_text(encoding="utf-8")).get("quizzes", [])

  if mod_filter.lower() != "all":
    items = [it for it in items if it.get("module", "").lower() == mod_filter.lower()]

  selected: list[dict[str, Any]] = []
  for it in items[:limit]:
    copy_it = dict(it)
    if hide:
      if drill_type == "flashcards":
        copy_it.pop("back", None)
      else:
        copy_it.pop("answer", None)
        copy_it.pop("explanation", None)
      copy_it["answer_hidden"] = True
    selected.append(copy_it)

  return {
      "command": "drill",
      "type": drill_type,
      "module": mod_filter,
      "hide_answers": hide,
      "limit": limit,
      "total_matched": len(items),
      "returned": len(selected),
      "items": selected,
  }


def main() -> None:
  parser = argparse.ArgumentParser(
      description="OI Tree Coach Skill CLI v2.0: sync, audit, package, lookup, and drill."
  )
  subparsers = parser.add_subparsers(dest="command", required=True)

  p_sync = subparsers.add_parser("sync", help="Sync notes into references/ and build index.json")
  p_sync.add_argument("--source", required=True, help="Source notes directory")
  p_sync.add_argument("--skill-dir", required=True, help="Target skill directory containing SKILL.md")
  p_sync.add_argument("--output", required=True, help="Output JSON report path")

  p_audit = subparsers.add_parser("audit", help="Audit SKILL.md, links, schemas, and C++ OI redlines")
  p_audit.add_argument("--skill-dir", required=True, help="Skill directory to audit")
  p_audit.add_argument("--output", required=True, help="Output JSON report path")

  p_pkg = subparsers.add_parser("package", help="Build portable .zip and optionally install globally")
  p_pkg.add_argument("--skill-dir", required=True, help="Skill directory to package")
  p_pkg.add_argument("--zip-path", required=True, help="Output .zip archive path")
  p_pkg.add_argument("--global-dir", default=None, help="Optional global Antigravity skills install directory")
  p_pkg.add_argument("--output", required=True, help="Output JSON report path")

  p_lookup = subparsers.add_parser("lookup", help="Query references/index.json with anti-spoiler lock")
  p_lookup.add_argument("--index", required=True, help="Path to references/index.json")
  p_lookup.add_argument("--query", required=True, help="Problem ID, tree, shorthand (树01-1), or keyword")
  p_lookup.add_argument("--limit", type=int, required=True, help="Maximum number of results per section")
  p_lookup.add_argument("--include-solutions", action="store_true", help="Unlock solution_file paths")
  p_lookup.add_argument("--output", required=True, help="Output JSON report path")

  p_drill = subparsers.add_parser("drill", help="Extract flashcards or micro-quizzes by module")
  p_drill.add_argument("--refs-dir", required=True, help="Path to references/ directory")
  p_drill.add_argument("--type", choices=["flashcards", "quizzes"], required=True, help="Drill asset type")
  p_drill.add_argument("--module", required=True, help="Module filter (S1, NOI2025, 热身01, 树01..树08, or all)")
  p_drill.add_argument("--limit", type=int, required=True, help="Maximum number of cards/questions")
  p_drill.add_argument("--hide-answers", action="store_true", help="Hide answers/explanations for closed-book quizzing")
  p_drill.add_argument("--output", required=True, help="Output JSON report path")

  args = parser.parse_args()

  if args.command == "sync":
    report = cmd_sync(args)
    write_json(report, Path(args.output))
  elif args.command == "audit":
    report = cmd_audit(args)
    write_json(report, Path(args.output))
    if report["status"] != "pass":
      print(f"Audit FAILED with {report['error_count']} error(s). See {args.output}", file=sys.stderr)
      sys.exit(1)
  elif args.command == "package":
    report = cmd_package(args)
    write_json(report, Path(args.output))
  elif args.command == "lookup":
    report = cmd_lookup(args)
    write_json(report, Path(args.output))
  elif args.command == "drill":
    report = cmd_drill(args)
    write_json(report, Path(args.output))
  else:
    print(f"Unknown command: {args.command}", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
  main()
