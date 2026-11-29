' Κρυφό git push (χωρίς παράθυρο κονσόλας). Καλείται από το post-commit.
Set sh = CreateObject("WScript.Shell")
log = sh.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\WEEE Platform\git_push.log"
sh.Environment("PROCESS")("GIT_TERMINAL_PROMPT") = "0"
sh.Environment("PROCESS")("GCM_INTERACTIVE") = "never"
rc = sh.Run("cmd /c git push -q origin HEAD >> """ & log & """ 2>&1 && echo %date% %time% push OK >> """ & log & """ || echo %date% %time% push FAILED >> """ & log & """", 0, False)
