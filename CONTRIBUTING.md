# Mitmachen / Contributing

## Deutsch

Danke, dass du helfen möchtest! Jede Rückmeldung ist willkommen, auch
kleine.

### Fehler melden oder Idee vorschlagen

1. Tab **Issues** öffnen und auf **New issue** klicken.
2. Kurz beschreiben:
   - was du gemacht hast und was passiert ist,
   - was du stattdessen erwartet hast,
   - Betriebssystem, Python-Version und welches AI-Coding-Tool (z. B.
     Codex, Claude Code) samt Version,
   - Sprachordner (`de/` oder `en/`).
3. Ausgaben gern anhängen, aber **vorher prüfen**: keine API-Schlüssel,
   Tokens, Passwörter, Benutzernamen oder privaten Pfade. Im Zweifel
   die Stelle durch `***` ersetzen.

### Meldung von deiner KI schreiben lassen

Keine Lust, alles selbst zusammenzusuchen? Kopiere diesen Text in dein
AI-Coding-Tool (geöffnet im Ordner `de/`), ersetze die erste Zeile durch
deine eigene Beschreibung und füge das Ergebnis dann als neues Issue
ein.

```text
Mein Problem: <beschreibe hier in eigenen Worten, was nicht klappt>

Schreib mir daraus eine Fehlermeldung für GitHub (Issue) zum Paket
provider_tokenburn_check. Ändere dabei nichts an meinem System, lies nur.

1. Finde heraus: Betriebssystem mit Version, Python-Version, dein eigener
   Name und deine Version als AI-Coding-Tool, und den Sprachordner (de/
   oder en/).
2. Wenn es eine Fehlermeldung oder Ausgabe gibt, nimm die wichtigsten
   Zeilen auf (höchstens 30).
3. Entferne vorher alles Private: API-Schlüssel, Tokens, Passwörter,
   Benutzernamen, E-Mail-Adressen und persönliche Ordnerpfade. Ersetze
   sie durch ***.
4. Gib mir das Ergebnis so aus, dass ich es nur kopieren muss:
   - Titel: eine Zeile
   - Text mit den Abschnitten "Was ist passiert", "Was habe ich
     erwartet", "Umgebung" und "Ausgabe"
5. Schick nichts selbst ab und leg kein Issue an. Ich kopiere es selbst.
```

### Eine Änderung vorschlagen (Pull Request)

1. Repo **forken** (Button oben rechts) und die Änderung in deinem Fork
   machen.
2. Einen **Pull Request** an `main` öffnen und kurz erklären, was er
   ändert und warum.
3. Bitte beachten:
   - **de/en gleich halten:** Änderungen an `audit.yaml`,
     `STARTPROMPT.md`, `AGENTS.md` oder `tools/` in **beiden**
     Sprachordnern nachziehen (gleiche Struktur und Schlüssel).
   - **Nur lesen:** Die Prüfung darf nichts am System des Nutzers ändern,
     löschen oder ins Netz schicken (außer der Webrecherche für
     `known_provider_incidents`).
   - **Ohne Zusatzpakete:** Die Werkzeuge laufen mit reinem Python 3.10+
     unter Windows, Linux und macOS.
   - Neue bekannte Provider-Bugs in `known_provider_incidents` mit Datum
     und Quelle (Link) eintragen.

### Lizenz

Das Paket steht unter **CC0** (gemeinfrei). Mit einem Beitrag stimmst
du zu, dass er ebenfalls unter CC0 veröffentlicht wird.

---

## English

Thanks for wanting to help! Every bit of feedback is welcome, even
small ones.

### Report a bug or suggest an idea

1. Open the **Issues** tab and click **New issue**.
2. Briefly describe:
   - what you did and what happened,
   - what you expected instead,
   - operating system, Python version and which AI coding tool (e.g.
     Codex, Claude Code) including its version,
   - language folder (`de/` or `en/`).
3. Feel free to attach output, but **check it first**: no API keys,
   tokens, passwords, user names or private paths. When in doubt,
   replace the part with `***`.

### Let your AI write the report

Don't want to gather everything yourself? Copy this text into your AI
coding tool (opened in the `en/` folder), replace the first line with
your own description, and paste the result into a new issue.

```text
My problem: <describe in your own words what is not working>

Turn this into a bug report for GitHub (issue) for the
provider_tokenburn_check package. Do not change anything on my system,
only read.

1. Find out: operating system and version, Python version, your own name
   and version as the AI coding tool, and the language folder (de/ or
   en/).
2. If there is an error message or output, include the most important
   lines (30 at most).
3. Remove anything private first: API keys, tokens, passwords, user
   names, email addresses and personal folder paths. Replace them with
   ***.
4. Give me the result ready to copy:
   - Title: one line
   - Body with the sections "What happened", "What I expected",
     "Environment" and "Output"
5. Do not submit anything or create an issue yourself. I will copy it
   myself.
```

### Propose a change (pull request)

1. **Fork** the repo (button at the top right) and make your change in
   your fork.
2. Open a **pull request** against `main` and briefly explain what it
   changes and why.
3. Please keep in mind:
   - **Keep de/en in sync:** apply changes to `audit.yaml`,
     `STARTPROMPT.md`, `AGENTS.md` or `tools/` in **both** language
     folders (same structure and keys).
   - **Read-only:** the audit must not change, delete or upload anything
     on the user's system (except the web research for
     `known_provider_incidents`).
   - **No extra packages:** the tools run on plain Python 3.10+ on
     Windows, Linux and macOS.
   - Add new known provider bugs to `known_provider_incidents` with a
     date and a source (link).

### License

This package is released under **CC0** (public domain). By contributing
you agree that your contribution is released under CC0 as well.
