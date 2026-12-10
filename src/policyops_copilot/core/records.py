"""Load JSON datasets from data/records and filter them by field and value.

Matching rules to implement and document:
- list fields (e.g. data_access): match if the list contains the value
- booleans: "true"/"false" strings compare to True/False
- case-insensitive string comparison
- unknown dataset or field: clear error listing the valid names
"""
