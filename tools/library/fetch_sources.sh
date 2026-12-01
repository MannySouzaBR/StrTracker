#!/usr/bin/env bash
# Baixa as fontes da biblioteca de exercícios (não versionadas; ~200 MB por causa das imagens do free-exercise-db).
set -e; cd "$(dirname "$0")"; mkdir -p sources; cd sources
[ -d fedb ] || git clone --depth 1 https://github.com/yuhonas/free-exercise-db fedb
[ -d ptbr ] || git clone --depth 1 https://github.com/gugeldev/exercicios-bd-ptbr ptbr
[ -d exm ]  || git clone --depth 1 https://github.com/exercemus/exercises exm
echo "ok — agora rode: python3 build.py"
