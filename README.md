# veingrep

A literal-only grep written in [Blood](https://blood-lang.org), built to
learn the language safely and to be measured against the workloads
promoted on blood-lang.org (bgrep vs ripgrep).

## Usage

```
veingrep [-l|--files-with-matches] [-c|--count] [-F] PATTERN [PATH]
veingrep [-E] PATTERN [PATH]        # regex when PATTERN has metacharacters
veingrep --files [PATH]
