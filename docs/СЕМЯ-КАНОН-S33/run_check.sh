#!/usr/bin/env bash
# СЕМЯ-КАНОН-S33 · полный канон проверки клеймов такта s33 (ОБА слоя за один прогон)
#
# Использование из клона rtynbirf/.github:
#   bash docs/СЕМЯ-КАНОН-S33/run_check.sh <validate_graph.py> <lex_naturae.py>
#
#   <validate_graph.py> — валидатор HUMAN-LFS v0.4; канонический носитель:
#     rtynbirf/singulyar-a0-audit · human-lfs/HUMAN_LFS_v0_4.zip (файл validate_graph.py)
#   <lex_naturae.py> — валидатор содержания; канонический носитель:
#     клон rtynbirf/lex-naturae (файл lex_naturae.py)
#
# Ожидаемо: STRUCTURE: PASS (5 nodes) · LOCK: ok · "valid": true · 7 клеймов SUPPORTED.
# exit 1 у lex_naturae = только single-evidence предупреждения (класс A-149, не блокирующие).
set -e
cd "$(dirname "$0")/../.."   # корень клона штаба (пути ниже — от корня)
VG="${1:?нужен путь к validate_graph.py (HUMAN-LFS v0.4 из singulyar-a0-audit)}"
LN="${2:?нужен путь к lex_naturae.py (клон rtynbirf/lex-naturae)}"
python3 "docs/СЕМЯ-КАНОН-S33/build_claims.py"
python3 "$VG" "docs/СЕМЯ-КАНОН-S33/BUILD_GRAPH.json"
python3 "$LN" "docs/СЕМЯ-КАНОН-S33/claims.json"
