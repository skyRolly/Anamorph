#!/bin/sh
# Anamorph Linux installer. Two modes - `--user` / `--system`, or chosen
# interactively when neither is given and stdin is a terminal:
#
#   1) Current user (default, no root)  VST3 -> ~/.vst3
#   2) System-wide  (needs root)        VST3 -> /usr/lib/vst3
#
# ~/.vst3 is the standard per-user VST3 folder and is scanned by most DAWs, so the
# recommended install needs no root at all. Running this script as root
# (sudo ./install.sh) selects system-wide mode. Consent is still required.
#
# An existing installation is replaced safely rather than overwritten: the previous
# version is kept until the new one is fully in place, so an interrupted install
# still leaves a working Anamorph behind and the next run recovers on its own. The
# Standalone remains portable in the archive and is not installed.
set -eu
umask 022

HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
VST3_SRC="$HERE/Anamorph.vst3"

SYS_VST3_DIR="/usr/lib/vst3"

# Only a system-wide install sets this; a per-user install never uses sudo.
SUDO=''

# Keep the complete R2 text in the installer, including for offline review.
print_licence() {
    cat <<'ANAMORPH_R2'
Anamorph free binary licence
RollyTech | English (US) | R2

These terms apply to an identified release issued by RollyTech.
Testing this installer does not turn an engineering build into a release.

1. Who and what this covers

This agreement is between RollyTech and you. If you act for a studio or
other organization, you must be authorized to bind it. This agreement
covers the Anamorph components, installer, documentation and resources
included with the identified version of this installation package. This
first offer is for users in the United States. No licence payment,
activation, account or subscription is required.

Read and keep these terms and the accompanying notices. Review the terms
here in the installer. Accept them explicitly to continue installation. If
you disagree, decline or cancel before installation. Downloading,
extracting, scanning a plug-in, opening a project, silence and prior
installations do not count as consent. Declining an update does not affect
an earlier licence or your ability to uninstall. This offer does not
authorize silent, portable, manual-copy or unattended deployment.

2. Permission to use the software

RollyTech grants you a non-exclusive, royalty-free licence to install and
run that release on multiple computers under your or your organization's
control. You may work offline, at home or in a professional studio. You
may record, mix, master, publish and sell your audio and deliver work to
clients. You owe no per-seat charge, credit or royalty to RollyTech for
these uses. You keep your rights in your audio, projects, performances and
presets. You remain responsible for other material used in them.

You may retain reasonable backup copies, including all terms, notices and
attribution. For each installation, you or an authorized representative
must make the affirmative choice in the supported installer. Independent
studios, contractors and clients obtain their own copies. You may share a
link to the official release information.

3. Boundaries of the grant

The software is licensed, not sold. RollyTech and the relevant rights
holders retain their interests in the software. Except as permitted here,
do not redistribute, sublicense, sell, lease, transfer, mirror, bundle or
host copies for third parties. Do not remove required notices or represent
an altered build as official. Sending your own music or session does not
give a client a copy of the plug-in. This licence gives no permission to
publish engineering packages, symbols, code or marks.

Subject to the exceptions below, this agreement grants no right to modify,
derive source from, disassemble or decompile the proprietary software.
Independent rights under law or another applicable licence remain intact,
including any protected backup, study, testing, repair, accessibility and
interoperability activities. Components covered by separate terms retain
those terms. See the exact NOTICE and THIRD_PARTY_LICENSES supplied with
the release. Nothing here reduces rights available under those terms.

4. Suggestions and privacy

Feedback is optional. If you choose to send a product suggestion, you
retain your rights in it and allow RollyTech to evaluate and implement it
and distribute the resulting improvements worldwide on a non-exclusive,
royalty-free basis. This does not authorize publishing your identity,
correspondence, audio, projects, code or attachments. Further uses require
separate permission. Do not submit confidential work or material you
cannot share.

Anamorph processes your sound locally. Read the privacy notice for
information about downloads and any support request you choose to send.
Accepting this licence gives no marketing consent.

5. Care, support and updates

Use a compatible system and host. Back up sessions and presets before
upgrading and begin at a safe monitor level. Support is offered on a
best-effort basis. No response time, upgrade, future download availability
or access to source is promised, subject to mandatory law.

6. Warranty

TO THE EXTENT PERMITTED BY LAW, THE SOFTWARE IS PROVIDED AS IS AND AS
AVAILABLE. ROLLYTECH DISCLAIMS IMPLIED WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NON-INFRINGEMENT. Operation without
interruption or compatibility with every host is not guaranteed. Mandatory
rights, guarantees and remedies survive. Some jurisdictions limit or
forbid exclusions, so these exclusions may not apply to you.

7. Responsibility

To the extent permitted by law, neither party is liable to the other for
indirect or consequential losses under this agreement. No exclusion
applies to fraud, intentional misconduct, gross negligence, death,
personal injury or any liability the law does not allow a party to limit.
No zero-dollar liability cap follows from the software being free.

8. Duration and ending use

The grant continues for the covered release until terminated. You may end
this agreement by removing your copies. If you materially breach it and
fail to correct a remediable breach within 30 days after written notice,
RollyTech may terminate it on written notice, subject to applicable law.
After termination remove your copies, except those legally required. You
keep your rights in your completed productions, session files, recordings
and user presets. Existing third-party permissions are unaffected.
Ownership, earlier suggestion permissions, accrued rights and provisions
needed to resolve a dispute continue to apply.

9. Disputes and contact

You may contact RollyTech at hello@rolly.tech to seek an informal
resolution. You do not have to contact support before exercising your
legal rights. This agreement imposes no mandatory arbitration, exclusive
forum or class-action waiver. The applicable law and courts are determined
by the rules that apply to the dispute. Statutory deadlines, mandatory
local rights and access to competent courts remain unaffected. A later
change of terms requires a new decision for the affected release.
ANAMORPH_R2
}

# A consistency check, not a signature. Verify the package before running it.
show_licence() {
    if ! digest=$(print_licence | sha256sum) || [ "$digest" != "2d20361cd6bdfca35fb39c1242713d64935019b00813027a6b74c9ca6a0d83f5  -" ]; then
        echo "Cannot verify the licence. Nothing was installed." >&2
        exit 1
    fi
    print_licence || exit 1
}

if [ "$#" -eq 1 ] && [ "$1" = --license ]; then
    show_licence
    exit 0
fi

[ -d "$VST3_SRC" ] || { echo "error: Anamorph.vst3 not found next to install.sh" >&2; exit 1; }

# ---------------------------------------------------------------- mode choice
# --user and --system select a destination only.
# Passing both is an error rather than a silent choice, since they differ in
# destination and in privilege; repeating one is fine.
requested=''
for arg in "$@"; do
    case "$arg" in
        --user|--system)
            _want=${arg#--}
            if [ -n "$requested" ] && [ "$requested" != "$_want" ]; then
                echo "error: --user and --system ask for different installs; pass one." >&2
                echo "       They differ in destination and in privilege, so there is no" >&2
                echo "       sensible way to honour both." >&2
                exit 1
            fi
            requested=$_want ;;
        -h|--help)
            echo "usage: ./install.sh [--user|--system|--license]"
            echo "  --user    install for the current user (~/.vst3) - the default"
            echo "  --system  install for all users (/usr/lib/vst3) - needs root"
            echo "  --license print the terms without installing"
            echo "Both installation modes require agreement in a terminal."
            exit 0 ;;
        *)
            echo "error: unrecognised option '$arg'" >&2
            echo "usage: ./install.sh [--user|--system|--license]" >&2
            exit 1 ;;
    esac
done

mode=user

if [ "$(id -u)" -eq 0 ]; then
    # Under sudo, which home directory $HOME names depends on the sudoers
    # configuration, so a per-user install run as root could land in /root or in
    # your own folder owned by root. Neither is what --user asked for.
    if [ "$requested" = user ]; then
        echo "error: --user cannot be combined with running as root: which home directory" >&2
        echo "       \$HOME names under sudo depends on the sudoers configuration, so the" >&2
        echo "       install location would not be predictable." >&2
        echo "       Re-run without sudo for a per-user install." >&2
        exit 1
    fi
    mode=system
    echo "Running as root - installing system-wide (for all users)."
elif [ -n "$requested" ]; then
    mode="$requested"
    if [ "$mode" = system ]; then
        echo "Installing system-wide (--system)."
    else
        echo "Installing for the current user (--user)."
    fi
elif [ -t 0 ]; then
    cat <<'EOF'
Anamorph Linux Installer

Choose installation location:

1) Install for current user (recommended)
   ~/.vst3

2) Install system-wide
   /usr/lib/vst3

EOF
    printf 'Select [1/2]: '
    choice=''
    read -r choice || exit 1
    case "$choice" in
        ''|1) mode=user   ;;
        2)    mode=system ;;
        *)    echo "Unrecognised answer '$choice' - using the default (current user)."
              mode=user ;;
    esac
else
    echo "Installation requires a terminal to read the licence." >&2
    exit 1
fi

# One local decision for each install, before staging, sudo or recovery.
if [ ! -t 0 ] || [ ! -t 1 ] || [ ! /proc/self/fd/0 -ef /proc/self/fd/1 ]; then
    echo "Read and answer the licence prompt in the same terminal." >&2
    exit 1
fi
show_licence
printf '\nAccept the licence and install (%s)? [y/N] ' "$mode"
if ! IFS= read -r decision; then decision=''; fi
case "$decision" in
    [yY]|[yY][eE][sS]) ;;
    *) echo "Cancelled. Nothing was installed." >&2; exit 1 ;;
esac
unset decision digest

# ------------------------------------------------------------ install helpers
# Both modes install the same way; only the elevation and the summary differ.

# A staging directory is reused only if this run could have created it: a real
# directory, owned by the account whose writes land in the plug-in folder, and
# not writable by anyone else. Anything it cannot establish is refused.
stage_dir_is_adoptable() {      # $1 = candidate, $2 = uid that must own it
    [ -L "$1" ] && return 1     # a symlink could aim the whole install elsewhere
    [ -e "$1" ] || return 0     # absent - we are about to create it ourselves
    [ -d "$1" ] || return 1     # a file wearing the directory's name
    _st=$(LC_ALL=C stat -c '%u %a' "$1" 2>/dev/null) || return 1
    [ "${_st%% *}" = "$2" ] || return 1
    case "${_st##* }" in
        *[2367][0-7]) return 1 ;;   # group-writable
        *[2367])      return 1 ;;   # other-writable
    esac
    return 0
}

# Creates the staging directory private to the installing account whatever the
# umask would otherwise have made it, so the next run can adopt it again.
make_stage_dir() {              # $1 = directory
    $SUDO mkdir -p "$1" 2>/dev/null || return 1
    $SUDO chmod 700 "$1" 2>/dev/null || return 1
    return 0
}

# An interrupted link probe leaves only regular, empty files belonging to
# the installing account. Preserve anything else at either reserved name.
clear_probe() {
    $SUDO /bin/sh -c '
        set -eu
        if [ -e "$1" ] || [ -L "$1" ]; then
            if [ ! -L "$1" ] && [ -f "$1" ] &&
               [ "$(stat -c "%u %s" -- "$1")" = "$(id -u) 0" ]; then
                rm -- "$1"
            else
                echo "error: occupied staging probe preserved: $1" >&2
                exit 1
            fi
        fi
    ' anamorph-clear-probe "$1"
}

# The new version is moved into place at the end, and a move is only safe within
# one filesystem - across one it becomes a copy, which is the partly-written
# plug-in this script exists to avoid. A hard link into the plug-in folder tests
# that in one step.
stage_dir_is_same_filesystem() {    # $1 = candidate, $2 = probe path in the destination
    # Status 2 means occupied scratch. Do not suggest removing it or
    # move on to a second stage while a parked bundle may be here.
    clear_probe "$1/.probe" || return 2
    $SUDO touch "$1/.probe" 2>/dev/null || return 1
    if $SUDO ln -T -- "$1/.probe" "$2" 2>/dev/null; then
        $SUDO rm -f -- "$1/.probe" "$2" 2>/dev/null || return 1
        return 0
    fi
    $SUDO rm -f -- "$1/.probe" 2>/dev/null || true
    return 1
}

# Chooses a temporary working directory for the new version, kept out of the
# folder your DAW scans whenever that is possible. Prints it and returns 0, or
# returns non-zero having printed nothing: no trustworthy directory means no
# install, rather than staging a copy somewhere another account can reach it.
# The two candidates tried here are the two `uninstall.sh` cleans up.
choose_stage_dir() {            # $1 = plug-in directory; prints the stage directory
    _probe="$1/.anamorph-probe"
    clear_probe "$_probe" || return 1
    # Who must own the directory: root when the copy is written with elevation,
    # the invoking user otherwise.
    if [ "$mode" = system ]; then _owner=0; else _owner=$(id -u); fi

    # An earlier install may have parked the previous version in either
    # candidate; whichever holds it has to be the one used, or it cannot be put
    # back. Same two tests as creating one.
    for _c in "${1%/*}/.anamorph-install-stage" "$1/.anamorph-install-stage"; do
        $SUDO test -d "$_c/Anamorph.vst3.prev" || continue
        if stage_dir_is_adoptable "$_c" "$_owner" \
           && stage_dir_is_same_filesystem "$_c" "$_probe"; then
            printf '%s\n' "$_c"
            return 0
        elif [ "$?" -eq 2 ]; then
            return 1
        fi
        echo "warning: a previous version of the plug-in is parked in" >&2
        echo "         $_c/Anamorph.vst3.prev," >&2
        echo "         but that directory is no longer usable for staging, so this run cannot" >&2
        echo "         put it back. It is left untouched. To recover it, make that directory" >&2
        echo "         usable again (it must be a real directory you own, not writable by" >&2
        echo "         others) and re-run this installer - that is the only thing that puts" >&2
        echo "         it back. './uninstall.sh' leaves it alone and says so; only" >&2
        echo "         './uninstall.sh --discard-parked' deletes it." >&2
    done

    for _c in "${1%/*}/.anamorph-install-stage" "$1/.anamorph-install-stage"; do
        stage_dir_is_adoptable "$_c" "$_owner" || continue
        make_stage_dir "$_c" || continue
        if stage_dir_is_same_filesystem "$_c" "$_probe"; then
            printf '%s\n' "$_c"
            return 0
        elif [ "$?" -eq 2 ]; then
            return 1
        fi
        # rmdir, not rm -rf: a directory with anything in it is left alone.
        $SUDO rmdir "$_c" 2>/dev/null || true
    done
    stage_dir_advice "$1"
    return 1
}

# What both modes print when no staging directory can be used. It names every
# candidate the loops above try, so the remedy is a command rather than a hunt.
stage_dir_advice() {            # $1 = plug-in directory
    echo "error: no usable staging directory beside $1." >&2
    echo "       One is present but is a symlink, owned by another account, or writable" >&2
    echo "       by others - this installer will not stage a privileged copy there." >&2
    echo "       Inspect and remove whichever of these exists, then re-run:" >&2
    echo "         ${1%/*}/.anamorph-install-stage" >&2
    echo "         $1/.anamorph-install-stage" >&2
}

# Puts back the previous version if an install was interrupted, then clears the
# temporary files. Runs once before installing and again if the script is stopped.
reconcile() {
    # On a system-wide install the staging directory belongs to root while this
    # script is still running as you, so looking inside it needs the same
    # elevation the writes do.
    if [ ! -e "$VST3_DEST" ] && $SUDO test -d "$PREV_VST3"; then
        $SUDO mv "$PREV_VST3" "$VST3_DEST" 2>/dev/null || true
    fi
    $SUDO rm -rf "$STAGE_VST3" 2>/dev/null || true
    # The kept copy is only discarded once the plug-in is back in place.
    if [ -e "$VST3_DEST" ]; then
        $SUDO rm -rf "$PREV_VST3" 2>/dev/null || true
    fi
    # The staging directory itself always goes, so an install stopped part-way
    # leaves nothing behind. rmdir declines one that still holds the kept copy.
    $SUDO rmdir "$STAGE_DIR" 2>/dev/null || true
}

# Inspect the staged copy in the same identity that sets its mode. chmod alone
# also succeeds on a directory, an empty file or a partially extracted module.
prepare_module() {
    $SUDO /bin/sh -c '
        set -efu
        export LC_ALL=C
        bundle=$1
        mode=$2
        module="$bundle/Contents/x86_64-linux/Anamorph.so"
        invalid() { printf "error: invalid staged module: %s\n" "$module" >&2; exit 1; }
        for part in "$1" "$1/Contents" "$1/Contents/x86_64-linux" "$module"; do
            [ ! -L "$part" ] || invalid
        done
        [ -f "$module" ] || invalid
        size=$(stat -c %s -- "$module")
        [ "$size" -ge 64 ] || invalid

        # ELF64, little-endian, current version, ET_DYN and EM_X86_64.
        header=$(od -An -v -tx1 -N20 -- "$module")
        set -- $header
        [ "$#" -eq 20 ] && [ "$1$2$3$4$5$6$7" = 7f454c46020101 ] || invalid
        shift 16
        [ "$1$2$3$4" = 03003e00 ] || invalid

        # Reject an advertised section table cut short during extraction.
        # This is a bounded shape check. Verify the ZIP checksum separately.
        offset=$(od -An --endian=little -tu8 -j40 -N8 -- "$module")
        table=$(od -An --endian=little -tu2 -j58 -N4 -- "$module")
        set -- $offset $table
        [ "$#" -eq 3 ] && [ "$1" -le "$size" ] || invalid
        if [ "$1" -ne 0 ]; then
            [ "$2" -eq 64 ] && [ "$3" -le "$(( (size - $1) / 64 ))" ] || invalid
        fi
        chmod 755 "$module"
        # A private extraction can leave root-only directories after cp -R.
        # Set only known staged paths, never a shared parent or the source.
        if [ "$mode" = system ]; then
            chmod 755 "$bundle" "$bundle/Contents" "$bundle/Contents/x86_64-linux"
            resources="$bundle/Contents/Resources"
            info="$resources/moduleinfo.json"
            [ ! -L "$resources" ] || invalid
            if [ -d "$resources" ]; then
                chmod 755 "$resources"
                [ ! -L "$info" ] || invalid
                if [ -f "$info" ]; then chmod 644 "$info"; fi
            fi
        fi
    ' anamorph-prepare-module "$STAGE_VST3" "$mode"
}

arm_traps() {
    trap 'reconcile' EXIT
    trap 'reconcile; exit 130' INT
    trap 'reconcile; exit 143' TERM
    trap 'reconcile; exit 129' HUP
}

# BEGIN plugin destination checks
# Check in the identity that will write. User installs never escalate home writes.
check_plugin_destination() {
    $SUDO /bin/sh -c '
        set -eu
        target=$1; mode=$2; owner=$(id -u); part=$(dirname -- "$target")
        fail() { printf "error: unsafe plug-in destination preserved: %s\n" "$1" >&2; exit 1; }
        case "$part" in /*) ;; *) fail "$part" ;; esac
        while [ "$part" != / ]; do
            [ ! -L "$part" ] || fail "$part"
            if [ -e "$part" ]; then
                [ -d "$part" ] || fail "$part"
                meta=$(stat -c "%u %a" -- "$part")
                uid=${meta%% *}; permissions=${meta#* }
                [ "$uid" = 0 ] || [ "$uid" = "$owner" ] || fail "$part"
                if [ "$mode" = system ]; then
                    case "$permissions" in
                        [1357][0-7][0-7][0-7]) ;;
                        *[2367][0-7]|*[2367]) fail "$part" ;;
                    esac
                fi
            fi
            part=$(dirname -- "$part")
        done
        [ ! -L "$target" ] || fail "$target"
        if [ -e "$target" ]; then
            [ -d "$target" ] && [ "$(stat -c %u -- "$target")" = "$owner" ] || fail "$target"
        fi
    ' anamorph-plugin-destination "$1" "$mode"
}
# END plugin destination checks

# ------------------------------------------------------- 1) current-user mode
if [ "$mode" = user ]; then
    [ -n "${HOME:-}" ] || {
        echo "error: HOME is not set, so there is no per-user location to install into." >&2
        echo "       Run 'sudo ./install.sh' for a system-wide install instead." >&2
        exit 1
    }
    VST3_DIR="$HOME/.vst3"
    VST3_DEST="$VST3_DIR/Anamorph.vst3"

    check_plugin_destination "$VST3_DEST"
    mkdir -p "$VST3_DIR"
    STAGE_DIR="$(choose_stage_dir "$VST3_DIR")" || exit 1
    STAGE_VST3="$STAGE_DIR/Anamorph.vst3"
    PREV_VST3="$STAGE_DIR/Anamorph.vst3.prev"


    # reconcile clears the staging directory, so make_stage_dir has to follow it
    # rather than precede it - these three lines belong in this order.
    reconcile
    arm_traps
    make_stage_dir "$STAGE_DIR" || {
        echo "error: could not create the staging directory $STAGE_DIR." >&2
        exit 1
    }

    cp -R "$VST3_SRC" "$STAGE_VST3"
    prepare_module

    # Only ever set the old version aside into an empty slot, so the copy kept
    # for you is always the one this run put there.
    if [ -e "$VST3_DEST" ]; then
        [ ! -e "$PREV_VST3" ] || {
            echo "error: $PREV_VST3 already holds a parked copy, so this run cannot set the" >&2
            echo "       previous version aside. Re-run './install.sh' to let it reconcile," >&2
            echo "       or remove that directory once you are sure of its contents." >&2
            exit 1
        }
        mv "$VST3_DEST" "$PREV_VST3"
    fi
    mv "$STAGE_VST3" "$VST3_DEST"
    # The install is complete here, so tidying up must not fail the run - but it
    # says what it could not remove rather than leaving you to find it.
    rm -rf "$PREV_VST3" 2>/dev/null || {
        echo "note: the previous version could not be removed and is left at" >&2
        echo "      $PREV_VST3." >&2
        echo "      The new version is installed and in use; that copy is only a" >&2
        echo "      leftover and is safe to delete." >&2
    }
    rmdir "$STAGE_DIR" 2>/dev/null || true
    trap - EXIT INT TERM HUP

    echo "Installed (current user only - no root needed):"
    echo "  VST3       -> $VST3_DEST"
    if [ -e "$SYS_VST3_DIR/Anamorph.vst3" ]; then
        echo "Note: an older system-wide install is still present, so Anamorph may appear"
        echo "      twice in your DAW and the older copy may load instead:"
        if [ -e "$SYS_VST3_DIR/Anamorph.vst3" ]; then echo "        $SYS_VST3_DIR/Anamorph.vst3"; fi
        echo "      Remove it with:  sudo ./uninstall.sh"
    fi
    echo "Rescan plug-ins in your DAW to pick it up. Uninstall later with:  ./uninstall.sh"
    exit 0
fi

# --------------------------------------------------------- 2) system-wide mode
if [ "$(id -u)" -ne 0 ]; then
    command -v sudo >/dev/null 2>&1 || {
        echo "error: a system-wide install needs root, but 'sudo' is not available." >&2
        echo "       Re-run and choose 1) install for current user (~/.vst3, no root needed)," >&2
        echo "       or run this script as root:  su -c './install.sh'" >&2
        exit 1
    }
    SUDO='sudo'
    echo "System-wide installation requires administrator privileges."
    echo "You may be prompted for your password."
fi

# Only the individual install steps are elevated, never the whole script.
priv() {
    $SUDO "$@" || {
        echo "System installation failed because permission was denied." >&2
        echo "Try using a user installation or ensure sudo access is available." >&2
        exit 1
    }
}

VST3_DIR="$SYS_VST3_DIR"
VST3_DEST="$VST3_DIR/Anamorph.vst3"

check_plugin_destination "$VST3_DEST"
priv mkdir -p "$VST3_DIR"
STAGE_DIR="$(choose_stage_dir "$VST3_DIR")" || exit 1
STAGE_VST3="$STAGE_DIR/Anamorph.vst3"
PREV_VST3="$STAGE_DIR/Anamorph.vst3.prev"


# Same order as the per-user branch above: reconcile clears the staging
# directory, so make_stage_dir follows it.
reconcile
arm_traps
make_stage_dir "$STAGE_DIR" || { echo "System installation failed: cannot create $STAGE_DIR" >&2; exit 1; }

priv cp -R "$VST3_SRC" "$STAGE_VST3"
prepare_module

# Same rule as the per-user branch: never park onto an occupied slot.
if [ -e "$VST3_DEST" ]; then
    $SUDO test ! -e "$PREV_VST3" || {
        echo "error: $PREV_VST3 already holds a parked copy, so this run cannot set the" >&2
        echo "       previous version aside. Re-run the installer to let it reconcile," >&2
        echo "       or remove that directory once you are sure of its contents." >&2
        exit 1
    }
    priv mv "$VST3_DEST" "$PREV_VST3"
fi
priv mv "$STAGE_VST3" "$VST3_DEST"
# The install is complete here; clearing the kept copy must not fail the run.
# A leftover in /usr needs root to remove, so it is named rather than swallowed.
$SUDO rm -rf "$PREV_VST3" 2>/dev/null || {
    echo "note: the previous version could not be removed and is left at" >&2
    echo "      $PREV_VST3." >&2
    echo "      The new version is installed and in use; that copy is only a" >&2
    echo "      leftover and is safe to delete." >&2
}
$SUDO rmdir "$STAGE_DIR" 2>/dev/null || true
trap - EXIT INT TERM HUP

echo "Installed (system-wide, all users):"
echo "  VST3       -> $VST3_DEST"
# The mirror of the per-user branch's warning: a per-user copy is scanned too,
# and many DAWs load it in preference to this one. Finding it needs your home
# rather than root's, which is what SUDO_USER answers. Kept in a subshell so a
# courtesy note can never fail an install that has already finished.
(
    user_home=''
    user_as=''
    if [ -n "${SUDO_USER:-}" ] && [ "$SUDO_USER" != root ]; then
        if command -v getent >/dev/null 2>&1; then
            user_home=$(getent passwd "$SUDO_USER" 2>/dev/null | cut -d: -f6)
        fi
        [ -n "$user_home" ] || user_home="/home/$SUDO_USER"
        user_as=" as $SUDO_USER"
    elif [ "$(id -u)" -ne 0 ]; then
        user_home="${HOME:-}"      # elevated per-operation; $HOME is still ours
    fi

    if [ -n "$user_home" ]; then
        _uv="$user_home/.vst3/Anamorph.vst3"
        if [ -e "$_uv" ]; then
            echo "Note: a per-user install is also present, so Anamorph may appear twice in"
            echo "      your DAW and the per-user copy may load instead of this one:"
            if [ -e "$_uv" ]; then echo "        $_uv"; fi
            echo "      Remove it${user_as} with:  ./uninstall.sh"
        fi
    fi
) || true

echo "Rescan plug-ins in your DAW to pick it up. Uninstall later with:  sudo ./uninstall.sh"
