# Third-party components and notices

The optional Windows x64 installer includes the unmodified files from the [Python 3.13.17 embeddable distribution](https://www.python.org/downloads/release/python-31317/), including its standard library and runtime dependencies. The Python Software Foundation license and third-party notices are installed in `runtime\LICENSE.txt`. The build verifies SHA-256 `9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38` before using that archive. The source checkout requires a separate Python installation. Neither build needs pip packages.

The official OpenAI.Codex application is installed separately. The Smart shortcut references its locally installed icon. Windows PowerShell, .NET Framework and Windows APIs are supplied by Windows.

The project-level licensing decision and original author attribution must be resolved by the rights holders before public redistribution; this document does not select or grant a license.
