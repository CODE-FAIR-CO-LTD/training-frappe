"""Public HTTP API of the Factory Training app (custom business actions only).

Every function here is a *thin* handler:

    1. accept and type-check the request parameters (type hints are validated by Frappe),
    2. call exactly one service function,
    3. return a small, predictable dictionary.

Standard CRUD (list / read / create / update / delete a Machine, Spare Part, ...) is NOT
implemented here: Frappe already provides it at /api/resource/<DocType> (v1) and
/api/v2/document/<DocType> (v2), with permissions, filtering and pagination.
See docs/API_DOCUMENTATION.md.
"""
