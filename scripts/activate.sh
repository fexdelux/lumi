#!/bin/bash

source "$HOME/.venvs/ovos312/bin/activate"

export PATH="$HOME/.local/bin:$PATH"
export LANG=C.UTF-8
export LC_ALL=C.UTF-8
export PYTHONIOENCODING=utf-8
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1

echo "LUMI Genesis - Development Environment"
python --version
uv --version
