#!/usr/bin/env zsh
#
# Key bindings
#

# Keymaps only exist for interactive ZLE sessions.
[[ -o interactive && -t 0 ]] || return
[[ -o zle ]] || return

bind_widget_if_exists() {
    local key="$1"
    local widget="$2"
    local keymap="${3:-}"

    if (( ${+widgets[$widget]} )); then
        if [[ -n "$keymap" ]]; then
            bindkey -M "$keymap" "$key" "$widget"
        else
            bindkey "$key" "$widget"
        fi
    fi
}

# emacs style (instead of -v)
bindkey -e

# Default Emacs-style key bindings reference {{{
#"^A" beginning-of-line
#"^B" backward-char
#"^C" SIGINT
#"^E" end-of-line
#"^F" forward-char
#"^H" backward-delete-char
#"^J" accept-line
#"^K" kill-line
#"^L" clear-screen
#"^N" down-line-or-history
#"^P" up-line-or-history
#"^T" fzf-file-widget
#"^U" kill-whole-line
#"^V" quoted-insert
#"^W" backward-kill-word
# }}}

# fzf zle widgets
bind_widget_if_exists '^ ' fzf-insert-file-path-widget
bind_widget_if_exists '^o' fzf-edit-widget
bind_widget_if_exists '^x^o' fzf-edit-all-widget

# back-tab key
bindkey "$terminfo[kcbt]" reverse-menu-complete

# edit command line with $EDITOR
autoload -Uz edit-command-line
zle -N edit-command-line
bindkey '^xe'  edit-command-line
bindkey '^x^e' edit-command-line

# expand the alias under the cursor into its definition (compsys widget)
bind_widget_if_exists '^xa' _expand_alias

# emoji-cli
if whence emoji::cli >/dev/null 2>&1; then
    zle -N emoji::cli
    bind_widget_if_exists '^h' emoji::cli
fi

# menu select {{{
#bindkey -M menuselect '^H' undo
#bindkey -M menuselect '^N' down-line-or-history
#bindkey -M menuselect '^P' up-line-or-history
#bindkey -M menuselect 'H' vi-backward-char
#bindkey -M menuselect 'J' vi-down-line-or-history
#bindkey -M menuselect 'K' vi-up-line-or-history
#bindkey -M menuselect 'L' vi-forward-char
# }}}

# zeno.zsh {{{

# Useful explicit zeno widgets.
bind_widget_if_exists '^g' zeno-ghq-cd

# History search: zeno on stem, else fzf, else the built-in pattern search.
if (( ${+widgets[zeno-history-selection]} )); then
    bindkey '^r' zeno-history-selection
elif (( ${+commands[fzf]} )); then
    bindkey '^r' fzf-history-widget
else
    bindkey '^r' history-incremental-pattern-search-backward
fi

# Keep core editing keys on plain zsh defaults.
# zeno-completion / auto-snippet widgets break redraw on Linux.
bindkey -M emacs '^I' expand-or-complete
bindkey -M viins '^I' expand-or-complete
bindkey ' ' self-insert
bind_widget_if_exists ' ' ealias-expand-space
bindkey -M emacs '^M' accept-line
bindkey -M viins '^M' accept-line

# Disabled until their behavior is understood.
# bind_widget_if_exists '^I' zeno-completion
# bind_widget_if_exists $'\e[105;5u' zeno-completion
# bind_widget_if_exists '^S' zeno-insert-snippet
# bind_widget_if_exists '^Xz' zeno-toggle-auto-snippet

# }}}

# zsh-autosuggestions {{{
bind_widget_if_exists '^_' autosuggest-execute
bind_widget_if_exists '^ ' autosuggest-accept
# }}}

# Shift+Enter inserts a literal newline instead of accepting the command line. {{{
bind_widget_if_exists $'\e[13;2u' insert-line-break
bind_widget_if_exists $'\e[13;2~' insert-line-break
bind_widget_if_exists $'\e[27;2;13~' insert-line-break
# }}}

# Word movement with Option+Left / Option+Right
bindkey '\e[1;3D' backward-word
bindkey '\e[1;3C' forward-word

# Some terminals send these instead
bindkey '\eb' backward-word
bindkey '\ef' forward-word

# Scroll up/down the history, not the lines
bindkey '^x^p' up-history
bindkey '^x^n' down-history
