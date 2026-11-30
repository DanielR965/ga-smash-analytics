import pytest
from ask import validate_sql, run_sql


# Each string runs as its own test. All of these must be blocked.
@pytest.mark.parametrize("sql", [
    "DROP TABLE events",
    "SELECT 1; DROP TABLE events",
    "SELECT * FROM secrets",
    "DELETE FROM events",  # a write that isn't DROP (UPDATE or INSERT on a real table)
])
def test_blocks_bad_sql(sql):
    with pytest.raises(ValueError):  # the exception type validate_sql raises
        validate_sql(sql)


# All of these must be allowed.
@pytest.mark.parametrize("sql", [
    "SELECT COUNT(*) FROM tournaments",
    "WITH big AS (SELECT * FROM events WHERE num_entrants >= 64) SELECT COUNT(*) FROM big",
    "SELECT tournament_id, name FROM events;",  # a normal SELECT with a trailing semicolon (should be stripped, not blocked)
])
def test_allows_good_sql(sql):
    validate_sql(sql)  # passes as long as this doesn't raise


# DuckDB can read files off disk with read_text / read_csv. A query that does
# this isn't a DROP and doesn't name a table, so it may slip past validate_sql.
def test_cannot_read_local_files():
    with pytest.raises(Exception):
        run_sql("SELECT * FROM read_text('requirements.txt')")