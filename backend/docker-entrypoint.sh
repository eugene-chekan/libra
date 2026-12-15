#!/bin/sh
# Starts the container's command as the user `libra`, never as root.
#
# The image starts as `libra` (USER in backend/Dockerfile), and then this
# script only checks that `libra` can write the data folder.
#
# A container started as root on purpose runs the root branch below: Railway
# with RAILWAY_RUN_UID=0, because it mounts volumes as root, or a one-time
# repair of a volume that an older image made. The script gives the data folder
# to `libra`, and then gives up root for good. The server and everything it
# starts run as `libra` either way.
set -eu

DATA_DIR=/app/data

# With LIBRA_ADMIN_PASSWORD set, the first start makes an admin account called
# LIBRA_ADMIN_USERNAME (default `admin`). A host with no shell into the
# container, such as Railway, needs this to have anybody who can sign in. Once
# any account exists, the command does nothing, so it is safe on every start.
# The arguments are put in front of the command: `setpriv ...` to run it as
# `libra`, or nothing.
create_first_admin() {
    if [ -n "${LIBRA_ADMIN_PASSWORD:-}" ]; then
        "$@" python -m app.cli create-admin --username "${LIBRA_ADMIN_USERNAME:-admin}" --if-missing
    fi
}

if [ "$(id -u)" = "0" ]; then
    # Every file, not only the folder: a new volume takes the folder's owner
    # from the image, while the files in it keep the owner that wrote them.
    find "$DATA_DIR" ! -user libra -exec chown libra:libra {} +
    # setpriv changes the user but not the environment, so HOME would stay
    # /root, which libra may not read. Libraries keep files under HOME: the
    # HuggingFace library failed the model download on "Permission denied:
    # /root/.cache/huggingface/token", and onnxruntime warned on stderr.
    HOME="$(getent passwd libra | cut -d: -f6)"
    export HOME
    create_first_admin setpriv --reuid=libra --regid=libra --init-groups
    exec setpriv --reuid=libra --regid=libra --init-groups "$@"
fi

# A file here that `libra` does not own fails later, in the middle of a write.
# So stop now, and say how to repair it.
not_libra="$(find "$DATA_DIR" ! -user libra -print -quit 2>/dev/null || true)"
if [ -n "$not_libra" ]; then
    echo "$not_libra does not belong to libra, most likely because an older image ran as root. Repair the volume once, then start as usual: docker compose run --rm --user root libra true" >&2
    exit 1
fi

create_first_admin
exec "$@"
