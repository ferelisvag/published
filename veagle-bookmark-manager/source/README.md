# Veagle Bookmark Manager: νέα έκδοση (manager)
- `source/`: ο κώδικας (`app.js`, `app.css`, `shell.html`, `text-*.js`) και το `build.py`.
- `source/text-en.js`: η αγγλική μετάφραση κάθε κειμένου. Νέο κείμενο μέσα σε `T$("…")` θέλει και γραμμή εκεί.
- Χτίζει το `app/index.html` και το ZIP στο `download/`. Μην τα αλλάζεις με το χέρι.
- Χτίσιμο: `py -X utf8 build.py "ηηεε ωωλλ"`.
- Δοκιμές: `test.js`, τρέχει μέσα στη σελίδα, στα ελληνικά, με `runTests()` και **σβήνει τη βιβλιοθήκη εκείνου του browser**.
- Κλειδιά που δεν αλλάζουν: IndexedDB `veaglebookmarks`, αποθήκη `kv`, κλειδί `lib`.
