#!/usr/bin/env zsh
#
# ZLE Widgets
#

# ZLE widgets require an interactive shell attached to a terminal.
[[ -o interactive && -t 0 ]] || return
[[ -o zle ]] || return

# bracketed-paste/url-quote-magic
#autoload -Uz bracketed-paste-magic
#zle -N bracketed-paste bracketed-paste-magic
#autoload -Uz url-quote-magic
#zle -N self-insert url-quote-magic

# inserts a literal newline
insert-line-break() {
    LBUFFER+=$'\n'
}
zle -N insert-line-break

# Expand the ealias before the cursor, then insert the space.
# Only names registered with ealias (20-aliases.zsh) that still hold the
# registered definition expand, so redefining one with alias stops it.
# Expand only at the end of a word: _expand_alias takes the whole word,
# which would drop the text after the cursor.
# _expand_alias leaves a name alone outside command position.
ealias-expand-space() {
    local word="${LBUFFER##*[[:space:];|&(]}"

    if [[ -z "$RBUFFER" || "$RBUFFER" == [[:space:]]* ]] &&
        (( ${+_ealiases[$word]} && ${+widgets[_expand_alias]} )) &&
        [[ "${aliases[$word]-}" == "${_ealiases[$word]}" ]]; then
        zle _expand_alias
    fi

    zle self-insert
}
zle -N ealias-expand-space

# File candidate generator for normal file picking.
_fzf_file_candidates() {
    if whence file-picker-files >/dev/null 2>&1; then
        # Shared file candidate generator managed by chezmoi:
        # dot_local/bin/executable_file-picker-files
        file-picker-files
    elif whence rg >/dev/null 2>&1; then
        rg --files --hidden --follow 2>/dev/null
    else
        find . -type f 2>/dev/null
    fi
}

# File candidate generator for no-ignore file picking.
_fzf_file_candidates_all() {
    if whence rg >/dev/null 2>&1; then
        rg --files --hidden --follow --no-ignore \
            -g '!.git' \
            -g '!Library' \
            -g '!.cache' \
            -g '!.Trash' \
            -g '!node_modules' \
            -g '!dist' \
            -g '!build' \
            2>/dev/null
    else
        find . -type f 2>/dev/null
    fi
}

_fzf_file_preview() {
    print -r -- 'bat --color=always --style=numbers --line-range=:200 {} 2>/dev/null || sed -n "1,200p" {} 2>/dev/null || file {}'
}

# Pick a file with fzf.
#
# Usage:
#   _fzf_pick_file normal
#   _fzf_pick_file all
_fzf_pick_file() {
    emulate -L zsh

    local mode="${1:-normal}"
    local file
    local preview_cmd

    command -v fzf >/dev/null 2>&1 || return 1

    preview_cmd="$(_fzf_file_preview)"

    case "$mode" in
        all)
            file="$(
                _fzf_file_candidates_all |
                    fzf \
                        --height '40%' \
                        --reverse \
                        --prompt='file> ' \
                        --preview "$preview_cmd" \
                        --preview-window 'right:60%:wrap'
            )" || return 1
            ;;
        normal|*)
            file="$(
                _fzf_file_candidates |
                    fzf \
                        --height '40%' \
                        --reverse \
                        --prompt='file> ' \
                        --preview "$preview_cmd" \
                        --preview-window 'right:60%:wrap'
            )" || return 1
            ;;
    esac

    [[ -n "$file" ]] || return 1

    print -r -- "$file"
}

# Insert a file path selected by fzf at the current cursor position.
fzf-insert-file-path-widget() {
    emulate -L zsh

    local file

    zle -I

    file="$(_fzf_pick_file normal)" || {
        zle reset-prompt
        return
    }

    file="${file#./}"

    LBUFFER+="${(q)file}"

    zle reset-prompt
}
zle -N fzf-insert-file-path-widget

# Open $EDITOR with fzf.
fzf-edit-widget() {
    emulate -L zsh

    local file
    local -a editor_cmd

    zle -I

    file="$(_fzf_pick_file normal)" || {
        zle reset-prompt
        return
    }

    editor_cmd=(${(z)${EDITOR:-vi}})

    "${editor_cmd[@]}" -- "$file" < /dev/tty > /dev/tty 2>&1
    zle reset-prompt
}
zle -N fzf-edit-widget

# Open $EDITOR with fzf without ignore.
fzf-edit-all-widget() {
    emulate -L zsh

    local file
    local -a editor_cmd

    zle -I

    file="$(_fzf_pick_file all)" || {
        zle reset-prompt
        return
    }

    editor_cmd=(${(z)${EDITOR:-vi}})

    "${editor_cmd[@]}" -- "$file" < /dev/tty > /dev/tty 2>&1
    zle reset-prompt
}
zle -N fzf-edit-all-widget

# Replace the command line with a history entry selected by fzf.
# The query starts with the text left of the cursor.
# Without fzf, fall back to the built-in pattern search.
fzf-history-widget() {
    emulate -L zsh
    zmodload -i zsh/parameter

    local selected
    local num

    if ! command -v fzf >/dev/null 2>&1; then
        zle history-incremental-pattern-search-backward
        return
    fi

    zle -I

    # fc prints "<event> <command>"; fzf shows only the command.
    # Looking the event up in $history keeps multi-line commands intact.
    selected="$(
        fc -rl 1 2>/dev/null |
            fzf \
                --height '40%' \
                --reverse \
                --tiebreak=index \
                --with-nth='2..' \
                --prompt='history> ' \
                --query="$LBUFFER"
    )"

    num="${${=selected}[1]}"
    num="${num%\*}"

    if [[ "$num" == <-> ]] && (( ${+history[$num]} )); then
        BUFFER="${history[$num]}"
        CURSOR=${#BUFFER}
    fi

    zle reset-prompt
}
zle -N fzf-history-widget

# url quote magic
autoload -Uz url-quote-magic
zle -N self-insert url-quote-magic

zmodload -i zsh/parameter
autoload -Uz zkbd

function _accept-line-with-url {
    unset POSTDISPLAY

    if [[ $BUFFER =~ ^https.*git ]]; then
        echo $BUFFER >> $HISTFILE
        fc -R
        BUFFERz="git clone $BUFFER && cd $(basename $BUFFER .git)"
        zle .kill-whole-line
        BUFFER=$BUFFERz
        zle .accept-line
    elif [[ $BUFFER =~ ^[[:space:]]?\$[[:space:]] ]]; then
        echo $BUFFER >> $HISTFILE
        fc -R
        BUFFERz="$(echo ${BUFFER/\$/} | xargs)"
        BUFFER=$BUFFERz
        zle .accept-line
    else
        zle .accept-line
    fi
}
zle -N accept-line _accept-line-with-url

# Bind <alt>+s to `git status`
function _git-status {
    zle .kill-whole-line
    BUFFER="git status"
    zle .accept-line
}
zle -N _git-status && bindkey '\es' _git-status

insert-last-command-output() {
    LBUFFER+="$(eval $history[$((HISTCMD-1))])"
}
zle -N insert-last-command-output && bindkey -M vicmd '\ew' insert-last-command-output

function prepend-sudo {
    if [[ $BUFFER != "sudo "* ]]; then
        BUFFER="sudo $BUFFER"; CURSOR+=5
    fi
}
zle -N prepend-sudo && bindkey -M vicmd s prepend-sudo

function reset_broken_terminal() {
    printf '%b' '\e[0m\e(B\e)0\017\e[?5l\e7\e[0;0r\e8'
}
autoload -Uz add-zsh-hook
add-zsh-hook -Uz precmd reset_broken_terminal

# python venv {{{
python_venv() {
    # A chpwd hook runs under the caller's options, such as a ( set -eu ... ) block.
    # Use its own, so a missing activate script or an unset variable cannot end that shell.
    setopt local_options no_err_exit unset
    MYVENV=./venv
    # when you cd into a folder that contains $MYVENV
    if [[ -d $MYVENV ]]; then
        source $MYVENV/bin/activate > /dev/null 2>&1
    # when you cd into a folder that doesn't, and a venv is active
    elif (( ${+functions[deactivate]} )); then
        deactivate > /dev/null 2>&1
    fi
    # A chpwd hook must not fail: under set -e, a failure ends the shell after any cd.
    return 0
}
autoload -U add-zsh-hook
add-zsh-hook chpwd python_venv

python_venv
#}}}
