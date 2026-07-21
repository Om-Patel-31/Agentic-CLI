param(
    [string]$Python = "py -3.10"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

Invoke-Expression "$Python -m venv .venv"
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -e .
& .\.venv\Scripts\om.exe init
