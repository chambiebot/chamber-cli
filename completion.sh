#!/usr/bin/env bash
# Chamber CLI shell completion for bash and zsh.
# Usage:
#   bash:  source <(chamber --show-completion bash)  OR  source completion.sh
#   zsh:   source <(chamber --show-completion zsh)   OR  source completion.sh

_chamber_completions() {
    local cur prev commands
    COMPREPLY=()
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"

    # Top-level commands
    commands="jobs gpus nodes costs capacity templates teams ray shell diagnose benchmark migrate audit config version"

    # Sub-commands per group
    local jobs_cmds="list submit cancel logs metrics predict profile"
    local gpus_cmds="list utilization"
    local nodes_cmds="list health-check cordon drain uncordon"
    local costs_cmds="summary breakdown forecast"
    local capacity_cmds="overview plan"
    local templates_cmds="list show create validate submit"
    local teams_cmds="list show"
    local ray_cmds="status submit logs"
    local shell_cmds="connect"
    local audit_cmds="list show"
    local config_cmds="set-key set-endpoint set-org set-role show"

    # Global flags
    local global_flags="--json --quiet --help --yes -y --dry-run --verbose -v"

    case "${prev}" in
        chamber)
            COMPREPLY=( $(compgen -W "${commands}" -- "${cur}") )
            return 0
            ;;
        jobs)
            COMPREPLY=( $(compgen -W "${jobs_cmds}" -- "${cur}") )
            return 0
            ;;
        gpus)
            COMPREPLY=( $(compgen -W "${gpus_cmds}" -- "${cur}") )
            return 0
            ;;
        nodes)
            COMPREPLY=( $(compgen -W "${nodes_cmds}" -- "${cur}") )
            return 0
            ;;
        costs)
            COMPREPLY=( $(compgen -W "${costs_cmds}" -- "${cur}") )
            return 0
            ;;
        capacity)
            COMPREPLY=( $(compgen -W "${capacity_cmds}" -- "${cur}") )
            return 0
            ;;
        templates)
            COMPREPLY=( $(compgen -W "${templates_cmds}" -- "${cur}") )
            return 0
            ;;
        teams)
            COMPREPLY=( $(compgen -W "${teams_cmds}" -- "${cur}") )
            return 0
            ;;
        ray)
            COMPREPLY=( $(compgen -W "${ray_cmds}" -- "${cur}") )
            return 0
            ;;
        shell)
            COMPREPLY=( $(compgen -W "${shell_cmds}" -- "${cur}") )
            return 0
            ;;
        audit)
            COMPREPLY=( $(compgen -W "${audit_cmds}" -- "${cur}") )
            return 0
            ;;
        config)
            COMPREPLY=( $(compgen -W "${config_cmds}" -- "${cur}") )
            return 0
            ;;
        diagnose|benchmark|migrate)
            # These take positional args; suggest flags
            COMPREPLY=( $(compgen -W "${global_flags}" -- "${cur}") )
            return 0
            ;;
    esac

    # Default: suggest flags
    if [[ "${cur}" == -* ]]; then
        COMPREPLY=( $(compgen -W "${global_flags}" -- "${cur}") )
    fi
    return 0
}

# Register for bash
if [ -n "${BASH_VERSION}" ]; then
    complete -F _chamber_completions chamber
fi

# Register for zsh
if [ -n "${ZSH_VERSION}" ]; then
    autoload -U +X bashcompinit && bashcompinit
    complete -F _chamber_completions chamber
fi
