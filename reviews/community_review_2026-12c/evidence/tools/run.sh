#!/bin/bash
# Запуск скрипта из tools/ в образе приложения: сеть есть, ключи из окружения приложения (не читаются и не печатаются).
# Пример: tools/run.sh collect_basics.py [--force]
A=<analysis-dir>
V=<work-root-v0.3>/02_work_v0.3
docker run --rm --env-file <author-dir> -e PYTHONDONTWRITEBYTECODE=1 -e ANALYSIS_ROOT=/a -e PACKAGE_ROOT=/repo \
  -v $A:/a -v $V:/repo:ro -w /a/tools <python-image> python "$@"
