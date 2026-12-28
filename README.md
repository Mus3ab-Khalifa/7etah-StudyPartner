# 7etah

An offline study helper for Grade 11 STEM on Windows. Type, paste or snip a question, and it shows the solution step by step. While you use it, it needs no internet and no account, and 7etah itself never goes online.

<p align="center">
  <img src="pictures/start.png" width="32%" alt="The start page with one tile for each subject">
  <img src="pictures/circuit.png" width="32%" alt="A question about two resistors: the answer from the library, a drawing of the circuit and the steps">
  <img src="pictures/genes.png" width="32%" alt="A question about pea plants: the answer from the library, a Punnett square and the steps">
</p>

## Download it, ready to run

For Windows 10 and 11 (64-bit). You need no Python and no other downloads.

1. Download both files from [Releases](../../releases): `7etah-part-1-of-2.zip` and `7etah-part-2-of-2.zip` (3.3 GB together).
2. Right-click the first file and choose **Extract All**. Windows suggests a folder that ends with `\7etah-part-1-of-2`. Delete that last part, then click **Extract**.
3. Do the same with the second file. Now everything is together in one folder named `7etah`. You can delete the two zip files.
4. Double-click `7etah.exe` in that folder.

Windows may say "Windows protected your PC", because 7etah has no paid signature. If you downloaded it from this page, click **More info** and then **Run anyway**.

Some Windows 11 PCs have **Smart App Control** turned on. It can block programs without a paid signature and allows [no exception for a single program](https://support.microsoft.com/en-us/windows/security/threat-malware-protection/smart-app-control-frequently-asked-questions), so 7etah may not start there.

It needs about 4 GB of free memory, and 7 GB of free disk space while you unpack it (4 GB afterwards). Do not put it into "Program Files". If English is not one of the languages of Windows, 7etah does not recognise snips of the past finals, and the AI works them out instead.

**Inside:** 37 finals of the STEM schools in Egypt from 2014-15 to 2024-25, with worked answers (1,416 questions). The answer sheets are not confirmed by the schools, and some have mistakes. The mistakes that were found are corrected in the answers that 7etah shows, not in the sheets.

## What it does

- **Opens over any program** with `Ctrl + Alt + Space`. `Ctrl + Alt + Q` snips a question from the screen. If another program already uses these keys, 7etah takes `Ctrl + Shift` instead.
- **Knows the past finals.** If a question is in its library, the answer and the steps appear at once. You can make a library of your own, too.
- **Works out new questions** with a small AI model on your own PC. "Explain" next to a step explains only that step.
- **Looks at figures itself.** It first says what it sees in the picture, so you can check that.
- **Calculates with code where it can**, because an AI makes mistakes with sums: circuits, vectors, friction, counting, probability, expansions, molar masses, solutions and scaling laws.
- **Draws** forces, graphs, circuits, pH scales and Punnett squares from the numbers in a typed question.
- **Practice tab:** asks you questions from your library and keeps your score for every topic.

This is a figure that was not in the library. The AI first says what it sees (left) and then solves the question (right):

<p align="center">
  <img src="pictures/figure.png" width="80%" alt="A velocity graph, what the AI sees in it, and the distance worked out in three steps">
</p>

## What to expect

The AI can be wrong. Check its answers, most of all when a figure decides.

- In a test with 25 figures that it had never seen, it got **10 right**. The window says so under every such answer.
- On the PC it was made for (Intel Core i5-7440HQ, 16 GB of memory, no graphics card needed) a new question takes 1 to 2 minutes, and one with a figure 2 to 3 minutes.
- While the AI works it takes 3.5 to 4 GB of memory. After 10 quiet minutes it leaves the memory.
- The window is drawn by Microsoft Edge WebView2, a part of Windows. In tests, that part contacted Microsoft twice by itself: once to look up the Windows account, and once with an error report after the window had stopped responding. If you want to rule that out, turn the Wi-Fi off. 7etah works the same.

## What is not in this repository

- **The AI model.** It is [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B), made by the Qwen team of Alibaba Cloud. 7etah only uses it: it was not trained here.
- **The engine** that runs the model, [llama.cpp](https://github.com/ggml-org/llama.cpp).
- **The past finals.** Like the model and the engine, they are in the version that is ready to run.
- **Test banks and textbooks.** They belong to their publishers, so they are not in any download here. You can add questions of your own, see below.

## Run it from the source code

This is only for people who want to change 7etah. You need Windows 10 or 11 (64-bit) with English among its languages, [Python 3.13](https://www.python.org/downloads/windows/) (64-bit), 4 GB of free disk space and 4 GB of free memory. The window is drawn by Microsoft Edge WebView2, which comes with Microsoft Edge.

1. Download this repository with **Code > Download ZIP**, unpack it and open a terminal in its folder.
2. Install the Python packages:
   ```
   python -m pip install -r requirements.txt
   ```
3. Download the engine, [llama-b13705-bin-win-cpu-x64.zip](https://github.com/ggml-org/llama.cpp/releases/download/b13705/llama-b13705-bin-win-cpu-x64.zip) (28 MB), and unpack it into a new folder named `engine`, so that there is a file `engine\llama-server.exe`.
4. Download these two files into a new folder named `models`:
   - [Qwen3.5-4B-Q4_K_M.gguf](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/resolve/main/Qwen3.5-4B-Q4_K_M.gguf) (2.7 GB), the AI
   - [mmproj-Qwen3.5-4B-Q8_0.gguf](https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF/resolve/main/mmproj-Qwen3.5-4B-Q8_0.gguf) (0.4 GB), its eyes
5. Make a question library. This one gets five example questions:
   ```
   python make_library.py example.csv
   ```
   Without `example.csv` the library stays empty, and the AI works out every question. To have the past finals instead, skip this step and copy the folder `data` out of `7etah-part-1-of-2.zip`.
6. Start it:
   ```
   python app\main.py
   ```

To close it, right-click the round button at the edge of the screen and choose **Quit**.

## Your own questions

Put them into a table like [example.csv](example.csv) (in Excel, save it as "CSV UTF-8"), move the old `data\kb.sqlite` away and run `make_library.py` with your table.

| Column | What goes in |
|---|---|
| `subject` | Biology, Chemistry, Physics, Math, Mechanics, Earth Science or Computer Science |
| `question` | the question with its choices: `... A) 1 A  B) 2 A  C) 3 A  D) 4 A` |
| `answer` | the letter, or the answer in words |
| `solution` | optional: the steps to show |
| `topic` | optional: a code from [app/los.py](app/los.py) such as `PH.2.04`, for the topics in the Practice tab |
| `exam`, `number` | optional: where the question comes from |
| `file`, `page` | optional: a PDF and its page, for the button "Open the page" |

The folder `data` holds your library, your results and your settings. `.gitignore` keeps it out of Git, together with the model and the engine. Only publish questions that you may share.

## What is where

| File | What it does |
|---|---|
| `app/main.py` | the window, the shortcuts and the snips |
| `app/tutor.py` | decides who answers: the library, exact code or the AI |
| `app/kb.py` | finds questions in the library |
| `app/server.py` | runs the engine, which only this PC can reach |
| `app/crib.py` | short rules for reading each kind of figure |
| `app/network.py`, `counting.py`, `chance.py`, `scaling.py` and others | exact calculations, one file for each kind |
| `app/web/` | what the window shows: HTML, CSS and JavaScript |
| `make_library.py` | makes the question library |

## Made with

| Part | Licence |
|---|---|
| [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) | Apache 2.0 |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | MIT |
| [PySide6 (Qt)](https://pyside.org) | LGPL 3.0 |
| [KaTeX](https://github.com/KaTeX/KaTeX), included in `app/web/katex` | MIT |
| [PyWinRT](https://github.com/pywinrt/pywinrt) | MIT |
| [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) | BSD 3-Clause, Apache 2.0 |
