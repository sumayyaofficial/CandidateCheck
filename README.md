# Candidate Check

Candidate Check is a local web application that helps candidates review their contact details before an HR interview. Candidates can fill in a form, reply to the interview assistant, or switch between the two. Both use the same draft and validation rules.

## How it works

1. Select **New candidate** to start with blank fields for full name, email address, phone number and postal address.
2. Enter details in any order. The form shows live feedback, and the assistant asks about the next field that needs attention. A single chat message can include both an email address and a phone number.
3. Select **Review details**. Correct invalid entries and check any unusual values, such as an email domain that differs from a common spelling by one letter.
4. Choose **Edit details** to make changes or **Confirm & save** to save the reviewed values. The assistant then displays the opening HR interview question.

The phone check accepts 10-digit Indian mobile numbers with an optional `+91` prefix. For the postal address, separate the street or locality, city and state with commas and end with a six-digit PIN code. These checks assess format and completeness. They cannot establish phone ownership, email delivery or whether an address exists.

## Technologies and implementation

| Component | Technology | How it is used |
| --- | --- | --- |
| Web interface | HTML, CSS and JavaScript | A responsive form and chat panel share live field feedback and a progress indicator. |
| Local server | Python `http.server` | Serves the interface, receives messages and handles live validation requests. |
| Validation | Python `re`, `unicodedata` and Levenshtein distance | Checks field formats, supports multilingual names and flags possible email domain typos. |
| Intent classification | Multinomial Naive Bayes | A classifier built with `Counter` and `math` learns word frequencies from labelled English phrases to recognize requests for help, repetition, deferral and answers. |
| Conversation management | Python `Chat` class | Tracks the active field, draft, messages and confirmation state. Only explicit confirmation saves changes. |
| Storage | SQLite | Saves confirmed values and their timestamped correction history in a single transaction. |

## How to run

Use Python 3.10 or later. The application uses the Python standard library and runs locally without additional packages, API keys or a separate database server.

### Browser mode

Extract the project archive and open Terminal in the directory containing the `CandidateCheck` folder. Run the following commands.

```bash
cd CandidateCheck
python3 app.py
```

If Terminal is already inside `CandidateCheck`, run only `python3 app.py`.

The browser opens automatically. If it does not open, use the URL printed in Terminal. The default is [http://127.0.0.1:8766/](http://127.0.0.1:8766/). If port 8766 is busy, the application selects a free port.

Keep Terminal open while using the application. Press **Control + C** to stop the server. To start the server without opening a browser automatically, run `python3 app.py --no-browser`.

Browser mode stores confirmed details and correction history in `demo.sqlite3` inside the project folder. All tabs connected to the same server share one active candidate. Starting a new candidate clears the active draft and leaves previously saved records in the database.

### Terminal mode

From inside `CandidateCheck`, run the following command.

```bash
python3 terminal.py
```

Follow the prompts and type `yes` to confirm or `no` to edit. Type `exit` to quit. Terminal mode uses an in-memory database, so its records disappear when the session ends.
