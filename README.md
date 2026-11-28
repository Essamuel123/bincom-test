# Bincom Test – Django Solution (Delta State 2011 Results)

## 1. Set it up and run it

1. **Install MySQL** (or use XAMPP/WAMP, which includes MySQL) and **Python 3.10+**.
2. **Import the database.** Download `bincom_test.sql` from the test link, then:
   ```bash
   mysql -u root -p -e "CREATE DATABASE bincom_test"
   mysql -u root -p bincom_test < bincom_test.sql
   ```
   (Or in phpMyAdmin: create a database `bincom_test` → Import → choose the file.)
3. **Install the Python packages:**
   ```bash
   pip install -r requirements.txt
   ```
   On Windows, if `mysqlclient` won't install, run `pip install pymysql` and add
   these two lines at the top of `bincom/__init__.py`:
   ```python
   import pymysql
   pymysql.install_as_MySQLdb()
   ```
4. **Set your DB password** if root has one. You can edit `DATABASES` in `bincom/settings.py`,
   or set environment variables: `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`.
5. **Run it:**
   ```bash
   python manage.py runserver
   ```
   Open http://127.0.0.1:8000

You don't need `python manage.py migrate`. The app uses the tables that already exist.

---

## 2. Understand the database first (the most important step)

The hierarchy is **State → LGA → Ward → Polling unit**, and the tables are linked like this:

| From | Column | Links to |
|---|---|---|
| `lga` | `state_id` | Delta State = **25** |
| `ward` | `lga_id` | `lga.lga_id` |
| `polling_unit` | `lga_id`, `ward_id` | `lga.lga_id`, `ward.ward_id` |
| `polling_unit` | `uniquewardid` | `ward.uniqueid` |
| `announced_pu_results` | `polling_unit_uniqueid` | **`polling_unit.uniqueid`** |

The traps the test is checking for:

- **`uniqueid` vs `polling_unit_id`.** Results are linked by `polling_unit.uniqueid` (the
  table's primary key), not by `polling_unit_id`. If you join on the wrong one, you get
  the wrong results.
- **One row per party.** A polling unit's result is stored as about 9 rows
  (PDP 802, DPP 719, ...), one per party, so you need to group or sum them.
- **`polling_unit_uniqueid` is text (varchar).** That's why the code converts IDs with `str()`.
- **`party_abbreviation` is only 4 characters.** "LABOUR" is stored as "LABO".

Before writing code, check this in phpMyAdmin:
```sql
SELECT * FROM announced_pu_results WHERE polling_unit_uniqueid = '8';
```

---

## 3. How the project is organised

```
bincom/settings.py      → MySQL connection settings
bincom/urls.py          → sends all URLs to the results app
results/models.py       → Python classes for the existing tables (managed = False)
results/views.py        → the logic for each page + 2 small JSON APIs
results/urls.py         → URL → view mapping
results/templates/      → HTML pages
results/static/         → CSS + chained.js (the chained dropdowns)
```

**Why `managed = False`?** The tables already exist in the dump. This setting tells Django
to read and write them but never create or change them through migrations.

---

## 4. Question 1: Result for one polling unit (`/polling-unit/`)

**Goal:** choose a polling unit and show each party's score.

**Steps:**
1. List Delta LGAs: `Lga.objects.filter(state_id=25)`.
2. **Chained combo box:** when the user picks an LGA, `chained.js` calls
   `/api/wards/?lga=<id>`, which returns that LGA's wards as JSON. When they pick a ward, it calls
   `/api/units/?lga=<id>&ward=<id>` and fills the polling unit box.
   When they pick a polling unit, the form submits automatically with `?pu=<uniqueid>`.
3. The view gets the results:
   ```python
   AnnouncedPuResult.objects.filter(polling_unit_uniqueid=str(pu_id))
   ```
   It then shows them in a table with a total.

SQL equivalent:
```sql
SELECT party_abbreviation, party_score
FROM announced_pu_results WHERE polling_unit_uniqueid = '8';
```

---

## 5. Question 2: Summed LGA result (`/lga-result/`)

**Goal:** add up all polling unit results in an LGA, **without** using `announced_lga_results`.

**Steps:**
1. A select box of LGAs. Choosing one submits the form (`onchange="this.form.submit()"`).
2. Get every polling unit in that LGA:
   ```python
   unit_ids = PollingUnit.objects.filter(lga_id=lga_id).values_list("uniqueid", flat=True)
   ```
3. Get their results, **group by party and sum**:
   ```python
   AnnouncedPuResult.objects.filter(polling_unit_uniqueid__in=[str(u) for u in unit_ids]) \
       .values("party_abbreviation").annotate(total=Sum("party_score"))
   ```

SQL equivalent (worth knowing for the interview):
```sql
SELECT r.party_abbreviation, SUM(r.party_score) AS total
FROM announced_pu_results r
JOIN polling_unit p ON p.uniqueid = r.polling_unit_uniqueid
WHERE p.lga_id = 17
GROUP BY r.party_abbreviation
ORDER BY total DESC;
```
You can then compare these numbers with `announced_lga_results` by hand. That comparison
is what the client wants, but the page itself must not use that table.

---

## 6. Question 3: Store results for a new polling unit (`/new-polling-unit/`)

**Goal:** one form that saves a new polling unit and a score for **every** party.

**Steps:**
1. Choose LGA → Ward (the same chained dropdown). Enter the polling unit name and number, and your name.
2. The form shows one number box per party. The party list comes from the `party` table,
   cut to 4 characters to match how results are stored.
3. On submit the view:
   - **validates** the input (ward chosen, name filled, scores are whole numbers ≥ 0).
     If anything is wrong, it shows the errors and keeps what the user typed.
   - inside `transaction.atomic()`, **inserts the polling unit** and then **one result row
     per party** (`bulk_create`). Because it's atomic, you never end up with a polling unit
     that has only half its results.
   - fills `entered_by_user`, `date_entered` and `user_ip_address` automatically.
   - redirects to the Question 1 page so the user sees the saved result.
     The new unit also counts in the LGA total immediately.

---

## 7. Where "user friendly" comes in (the hint)

- Chained dropdowns LGA → Ward → Polling unit, so the user never types an ID.
- Dropdowns stay disabled until the step before them is chosen, with clear placeholders.
- Pages update when a selection changes, with no extra button to press.
- Clear error messages, and the form keeps your input after an error.
- Results are sorted highest first and include totals. The layout works on mobile.

## 8. Submitting

Push the project to GitHub (don't include any password) and include the link. If they
ask for hosting, PythonAnywhere's free tier supports Django + MySQL.
