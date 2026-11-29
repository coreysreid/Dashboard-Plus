# tests/bank_files/  (summary: invented bank CSV files for Money's bank file tests, decision 0150; never a real statement)
| Entry | What it is | Open it when |
|---|---|---|
| au-everyday-signed-ddmm.csv | Australian style: one signed Amount column, DD/MM dates, a full card number in a description, a code, and an Account number column that is never brought in | testing masking, DD/MM dates or a signed amount |
| au-everyday-later-overlap.csv | A later download from the same account whose first two rows overlap the file above | testing repeats across overlapping files |
| us-checking-debit-credit-mmdd.csv | US style: separate Debit and Credit columns, MM/DD dates, a dollar sign and a Routing Number column that is never brought in | testing two amount columns or MM/DD dates |
| uk-current-signed-balance.csv | UK style: one signed Amount column, DD/MM dates and a Balance column that is not brought in | testing a file with a balance column |
