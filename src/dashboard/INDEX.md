# src/dashboard/  (summary: the program package)
| Entry | What it is | Open it when |
|---|---|---|
| __init__.py | Dashboard Plus: a local-first home dashboard (package root). | checking the version |
| __main__.py | Command-line entry point: open the dashboard, or close a running one safely. | changing how it starts |
| errors.py | Errors whose message is written for the person using the program, not a programmer. | adding an error people will see |
| data_location.py | Choose the data folder: --data if given, Application Support inside a Mac app, else ./data. | changing where records are kept by default |
| launching.py | Starting well on every computer (decision 0386): one start at a time, a data folder that can be written to, opening the browser or saying the address, and how to open the program again in this system's own words. | changing what is said when it cannot start or the browser does not open |
| textfiles.py | Reading a text file a person may have saved with Notepad, PowerShell or Excel: with or without a byte-order mark, or in UTF-16. | changing how a settings or module file is read |
| server.py | Start and stop the local web server, and remember how to reach it. | changing startup, closing or ports |
| core/ | Core services: records, links, review, audit, backups | changing anything topic-neutral |
| web/ | Web layer: pages, forms, Agent API | changing screens or the API |
| connector/ | The local connector an AI assistant's app starts to use the helper API (MCP over stdio) | changing how assistants connect |
| packs/ | Country packs: national emergency numbers, bodies and water amounts, each sourced and dated (decision 0193) | changing a country's pack |
