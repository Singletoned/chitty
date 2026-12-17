# Reproduce the README demo GIF from the repository root:
#   vhs docs/demo.tape

Output docs/demo.gif

Require git
Require chitty

Set Shell "bash"
Set FontSize 16
Set Width 1040
Set Height 580
Set Padding 20
Set Theme "Catppuccin Mocha"
Set TypingSpeed 35ms
Set WindowBar Colorful

Hide
Type `export PS1="$ " CHITTY_ACTOR=ed GIT_CONFIG_GLOBAL=/dev/null`
Enter
Type `export GIT_AUTHOR_NAME=ed GIT_AUTHOR_EMAIL=ed@example.com GIT_COMMITTER_NAME=ed GIT_COMMITTER_EMAIL=ed@example.com`
Enter
Type `DEMO_DIR=/tmp/chitty-demo && rm -rf "$DEMO_DIR" && export XDG_DATA_HOME="$DEMO_DIR/data" && mkdir -p "$DEMO_DIR/app" && cd "$DEMO_DIR/app"`
Enter
Type `git init -q -b main && echo "# app" > README.md && git add README.md && git commit -q -m "Start app"`
Enter
Type "clear"
Enter
Sleep 500ms
Show

Type "chitty init --autocommit"
Enter
Sleep 1.5s

Type `chitty add "Add search" -d "Search titles and bodies." --ac "Matches title" --ac "Ignores case"`
Enter
Sleep 1.2s

Type `chitty add "Fix crash on empty files" -d "Empty files raise IndexError." -l bug`
Enter
Sleep 1.2s

Type "chitty list"
Enter
Sleep 1.8s

Type "chitty edit 1 -s doing --check 1"
Enter
Sleep 1.2s

Type "cat chitty/tasks/TASK-1--add-search.md"
Enter
Sleep 2.5s

Type "git log --oneline"
Enter
Sleep 2.5s

Hide
Type `cd / && rm -rf "$DEMO_DIR"`
Enter
