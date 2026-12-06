#!/usr/bin/env zsh
#
# Aliases
#

# +────────+
# │ EALIAS │
# +────────+
# ealias defines an alias that the space widget (06-widgets.zsh) expands in
# place, so the command line and history show the real command.
# Usage: ealias name='command' [name='command' ...]
typeset -gA _ealiases
ealias() {
    local def

    for def in "$@"; do
        if [[ "$def" != ?*=* ]]; then
            print -u2 -r -- "ealias: expected name=value: $def"
            return 1
        fi
        alias -- "$def" || return
        _ealiases[${def%%=*}]="${def#*=}"
    done
}

# +────────+
# │ CONFIG │
# +────────+
ealias cdot='cd ~chezmoi'
ealias cdv='cd ~nvim'

# +───────────────────+
# │ COMMAND SHORTCUTS │
# +───────────────────+
ealias me='builtin print -P "%F{blue}$(whoami)%f @ %F{cyan}$(uname -a)%f"'

# +───────+
# │ MISC. │
# +───────+
#alias -- +x='chmod +x'
#alias -- \?='which'
ealias gen-token='openssl rand -base64 32'
ealias show-env='env | sort'
ealias show-path='print -l $path'

function show-sys {
    print -r -- "$(uname -srm)"
    case "$OSTYPE" in
        darwin*)
            sw_vers
            ;;
        linux*)
            [[ -r /etc/os-release ]] && (. /etc/os-release && print -r -- "$PRETTY_NAME")
            ;;
    esac
}

# +──────────────+
# │ NETWORK INFO │
# +──────────────+
if [[ "$OSTYPE" == darwin* ]]; then
    ealias ports='sudo lsof -nP -iTCP -sTCP:LISTEN'
else
    ealias ports='sudo ss -tlnp'
fi
#alias ping='ping -c 10'

# +─────────+
# │ DEFAULT │
# +─────────+
if whence bat > /dev/null; then
    ealias bat="bat --color=always"
fi

# eza
if whence eza > /dev/null; then
    ealias la='eza -abghilmu'
    #alias la="eza -alh --git --time-style long-iso"
    ealias ll="eza -lh  --git --time-style long-iso"
    #alias ll='eza -al'
    ealias ls='eza --git --group-directories-first'
    #alias ls="eza"
    ealias tree='eza --tree'
elif whence gls > /dev/null; then
    ealias ls='gls --color=auto'
    ealias ll='ls -lh'
    ealias la='ls -alh'
else
    ealias ll='ls -lh'
    ealias la='ls -alh'
fi

# nvim
if command nvim --version > /dev/null 2>&1; then
    ealias vi='nvim' vim='nvim'
fi

# sed
if whence gsed > /dev/null; then
    ealias sed='gsed'
fi

# zellij
if whence zellij > /dev/null; then
    ealias zj='zellij attach --create main'
    ealias za='zellij attach --create'
fi
