#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

source "$(dirname "${BASH_SOURCE[0]}")/website-common.sh"

usage() { echo "Usage: site-env-check <project> [--example <file>] [--env <file>] [--json]"; }
[[ ${1:-} == -h || ${1:-} == --help ]] && { usage; exit 0; }
[[ $# -ge 1 ]] || { usage >&2; exit 2; }

project_arg="$1"; shift
example='' env_file='' json=false
while (($#)); do
  case $1 in
    --example|--env)
      [[ $# -ge 2 && -n $2 && $2 != --* ]] || { log_error "Expected a file after $1" >&2; exit 2; }
      if [[ $1 == --example ]]; then example="$2"; else env_file="$2"; fi
      shift 2 ;;
    --json) json=true; shift ;;
    *) log_error "Unknown option: $1" >&2; exit 2 ;;
  esac
done

if $json; then
  # Automation must check the exact directory, never search or unpack a ZIP.
  [[ -d $project_arg ]] || { log_error "JSON mode requires an existing project directory" >&2; exit 2; }
  project="$project_arg"
  export LC_ALL=C
else
  project="$(website_resolve_project "$project_arg")"
fi

example="${example:-$project/.env.example}"
env_file="${env_file:-$project/.env}"
if $json; then
  [[ -f $example && -r $example ]] || { log_error "Environment example is missing or unreadable" >&2; exit 2; }
  if [[ -e $env_file || -L $env_file ]]; then
    [[ -f $env_file && -r $env_file ]] || { log_error "Environment file is unreadable or not a regular file" >&2; exit 2; }
  fi
else
  [[ -f $example ]] || { log_error "Environment example not found: $example" >&2; exit 1; }
fi

env_keys() {
  sed -nE 's/^[[:space:]]*(export[[:space:]]+)?([A-Za-z_][A-Za-z0-9_]*)=.*/\2/p' -- "$1" | sort -u
}

expected="$(mktemp)" actual=''
trap 'rm -f "$expected" "$actual"' EXIT
actual="$(mktemp)"

load_keys() {
  env_keys "$example" > "$expected" || return 1
  if [[ -f $env_file ]]; then env_keys "$env_file" > "$actual"; fi
}

if $json; then
  load_keys 2>/dev/null || { log_error "Could not read environment settings" >&2; exit 2; }
else
  load_keys
fi

missing="$(comm -23 "$expected" "$actual")"

if $json; then
  status=ok
  [[ -z $missing ]] || status=missing
  printf '{"schema_version":1,"status":"%s","missing_keys":[' "$status"
  separator=''
  if [[ -n $missing ]]; then
    while IFS= read -r key; do
      # env_keys only emits ASCII shell identifiers, which need no JSON escaping.
      printf '%s"%s"' "$separator" "$key"
      separator=,
    done <<< "$missing"
  fi
  printf ']}\n'
  [[ $status == ok ]] && exit 0
  exit 1
fi

extra="$(comm -13 "$expected" "$actual")"
echo "Example: $example"
echo "Environment: $env_file"
echo "Expected keys: $(wc -l < "$expected" | tr -d ' ')"
if [[ -n $missing ]]; then
  echo "Missing keys:"
  sed 's/^/ - /' <<< "$missing"
else
  echo "Missing keys: none"
fi
if [[ -n $extra ]]; then
  echo "Additional keys (values hidden):"
  sed 's/^/ - /' <<< "$extra"
fi
[[ -z $missing ]]
