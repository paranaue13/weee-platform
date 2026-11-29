' Κρυφό git push (χωρίς παράθυρο κονσόλας). Καλείται από το post-commit.
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
sh.Run "cmd /c """ & fso.GetParentFolderName(WScript.ScriptFullName) & "\push_hidden.cmd""", 0, False
