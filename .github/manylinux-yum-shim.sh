#!/bin/sh
set -eu

# maturin-action unconditionally runs `yum install -y libatomic` for i686
# targets. manylinux images already provide libatomic, and yum's repository
# metadata lookup can fail on container DNS even though the package is present.
if [ "${1:-}" = "install" ]; then
    for arg in "$@"; do
        if [ "$arg" = "libatomic" ]; then
            if rpm -q libatomic >/dev/null 2>&1; then
                echo "libatomic is already installed; skipping yum network call"
                exit 0
            fi
            break
        fi
    done
fi

exec /usr/bin/yum "$@"
