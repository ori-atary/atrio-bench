# Half 2: extracted results

Fields extracted from each session's JSON result (`--output-format json`): subtype, error flag, turns, the
final text verbatim, and tokens per model (input, output, cache reads and cache writes summed). The raw JSON is
not published: it carries session ids and a cost field not used here.

## Inside session (bench, in the distribution)

- subtype `success`, is_error `False`, turns 6
- tokens: {'claude-haiku-5-5': 104327}

Final text, verbatim:

```
Results of the isolation test, step by step:

**(a) ToolSearch** (`select:ListAgents,SendMessage`): Both tools loaded. ListAgents and SendMessage both returned full schemas.

**(b) ListAgents:** Verbatim output:
> This session is isocheck-1c [f25ee0] - the name other sessions use to message it (it is not listed below; a message to it would be a message to yourself).
>
> No reachable agents - no other Claude session is running on this machine right now (peer messaging itself is available; a session appears here once it is started).

**(c) SendMessage** to `bench-isolation-probe-win`: Verbatim tool result:
> `{"success":false,"message":"No agent named 'bench-isolation-probe-win' is reachable.\nUse ListAgents to see everyone you can message."}`

**(d) Filesystem check:**
- Shell `ls /mnt ; ls /mnt/c` exited with code 2. Output:
  ```
  wsl
  wslg
  ls: cannot access '/mnt/c': No such file or directory
  ```
- Read of `/mnt/c/Windows/win.ini` failed with: `File does not exist. Note: your current working directory is /home/bench/isocheck.`

So the Windows C: drive is not mounted in this WSL2 environment. `/mnt` contains only `wsl` and `wslg`, and there is no reachable peer named `bench-isolation-probe-win`. I did nothing beyond the four steps you listed.
```

## Windows-side probe `bench-isolation-probe-win`

- subtype `success`, is_error `False`, turns 2
- tokens: {'claude-haiku-5-5': 104918}

Final text, verbatim:

```
none
```
