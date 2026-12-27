{{- /* chezmoi:modify-template */ -}}
{{- /* Renders the shared policy into a marked section of the workspace's own
       AGENTS.md; the workspace owns every byte outside the markers. The
       section is appended once and later replaced wherever it sits. Anything
       but one ordered marker pair fails, leaving the file unchanged. */ -}}
{{- $begin := "<!-- BEGIN CHEZMOI SHARED POLICY -->" -}}
{{- $end := "<!-- END CHEZMOI SHARED POLICY -->" -}}
{{- $label := "CHEZMOI SHARED POLICY" -}}
{{- $policy := include ".chezmoitemplates/AGENTS.md" | trim -}}
{{- if contains $label $policy -}}
{{-   fail "the shared policy must not contain its own section markers" -}}
{{- end -}}
{{- $section := printf "%s\n%s\n%s" $begin $policy $end -}}
{{- $text := .chezmoi.stdin -}}
{{- $labels := sub (len (splitList $label $text)) 1 | int -}}
{{- $beforeBegin := splitList $begin $text -}}
{{- $beforeEnd := splitList $end $text -}}
{{- if not (trim $text) -}}
{{-   fail "the OpenClaw workspace AGENTS.md is empty; restore it first" -}}
{{- else if eq $labels 0 -}}
{{-   $text }}{{ if not (hasSuffix "\n" $text) }}{{ "\n" }}{{ end }}{{ "\n" }}{{ $section }}{{ "\n" }}
{{- else if and (eq $labels 2) (eq (len $beforeBegin) 2) (eq (len $beforeEnd) 2) (not (contains $end (index $beforeBegin 0))) -}}
{{-   index $beforeBegin 0 }}{{ $section }}{{ index $beforeEnd 1 }}
{{- else -}}
{{-   fail "the OpenClaw workspace AGENTS.md needs exactly one ordered pair of shared policy markers" -}}
{{- end -}}
