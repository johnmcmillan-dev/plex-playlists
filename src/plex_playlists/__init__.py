import os

# plexapi re-downloads a whole track whenever a field is empty (year, genres...), one request per
# track. Turn that off: we only read what search/history already returned.
os.environ.setdefault("PLEXAPI_PLEXAPI_AUTORELOAD", "false")
