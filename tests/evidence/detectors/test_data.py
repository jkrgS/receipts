import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols

PANDAS = "import pandas as pd\n"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(PANDAS + "df = pd.read_csv('a.csv')\n", ["<module>"], id="read-csv"),
        pytest.param(PANDAS + "df = pd.read_json('a.json')\n", ["<module>"], id="read-json"),
        pytest.param(
            PANDAS + "def load():\n    return pd.read_parquet('a.pq')\n",
            ["load"],
            id="read-parquet",
        ),
        pytest.param(PANDAS + "df = pd.DataFrame({'a': [1]})\n", ["<module>"], id="dataframe"),
        pytest.param(
            "import pandas\ndf = pandas.DataFrame()\n", ["<module>"], id="unaliased-package"
        ),
        pytest.param(
            "from pandas import DataFrame, read_csv\ndf = read_csv('a')\n",
            ["<module>"],
            id="from-import",
        ),
        pytest.param("import pandas.io\ndf = x.read_csv('a')\n", ["<module>"], id="submodule"),
        pytest.param(
            PANDAS + "a = pd.read_csv('a')\nb = pd.read_csv('b')\n", ["<module>"] * 2, id="two"
        ),
        pytest.param("df = pd.read_csv('a.csv')\n", [], id="no-pandas-import"),
        pytest.param("import polars as pl\ndf = pl.read_csv('a')\n", [], id="another-library"),
        pytest.param("from .pandas import x\ndf = read_csv('a')\n", [], id="relative-import"),
        pytest.param(PANDAS + "df = pd.read_excel('a.xlsx')\n", [], id="another-reader"),
        pytest.param(PANDAS + "df = pd.read_csv_x('a')\n", [], id="longer-name"),
        pytest.param(PANDAS + "df = pd.DataFrames()\n", [], id="longer-class-name"),
        pytest.param(PANDAS + "df = pd.DataFrame\n", [], id="not-called"),
        pytest.param(PANDAS + "df = pd.read_csv('a'\n", [], id="does-not-parse"),
    ],
)
def test_dataframe(source: str, expected: list[str]) -> None:
    assert find_symbols("pandas.dataframe", "etl/load.py", source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(PANDAS + "t = df.groupby('k').sum()\n", ["<module>"], id="direct-sum"),
        pytest.param(PANDAS + "t = df.groupby('k')['v'].mean()\n", ["<module>"], id="subscript"),
        pytest.param(
            PANDAS + "t = df.groupby('k')[['a', 'b']].max()\n", ["<module>"], id="list-subscript"
        ),
        pytest.param(
            PANDAS + "def f(df):\n    return df.groupby('k').agg({'v': 'sum'})\n", ["f"], id="agg"
        ),
        pytest.param(
            PANDAS + "t = df.groupby('k').aggregate('sum')\n", ["<module>"], id="aggregate"
        ),
        pytest.param(PANDAS + "t = df.groupby('k').apply(f)\n", ["<module>"], id="apply"),
        pytest.param(PANDAS + "t = df.groupby('k').size()\n", ["<module>"], id="size"),
        pytest.param(PANDAS + "t = df.groupby(['a', 'b']).count()\n", ["<module>"], id="count"),
        pytest.param(PANDAS + "t = df.groupby('k')['v'].median()\n", ["<module>"], id="median"),
        pytest.param(PANDAS + "t = df.groupby('k').min()\n", ["<module>"], id="min"),
        pytest.param(
            PANDAS + "t = df.groupby('k').sum().reset_index()\n", ["<module>"], id="then-more"
        ),
        pytest.param(PANDAS + "t = pd.groupby('k').sum()\n", ["<module>"], id="dotted-on-pandas"),
        pytest.param(
            PANDAS + "t = df.groupby('k')['v'].sum() + df.groupby('j').sum()\n",
            ["<module>"] * 2,
            id="two",
        ),
        pytest.param(PANDAS + "g = df.groupby('k')\nt = g.sum()\n", [], id="through-a-name"),
        pytest.param(
            PANDAS + "t = df.groupby('k')['a']['b'].sum()\n", [], id="through-two-subscripts"
        ),
        pytest.param(PANDAS + "t = df.groupby('k')\n", [], id="no-aggregation"),
        pytest.param(PANDAS + "t = df.groupby('k').sum\n", [], id="aggregation-not-called"),
        pytest.param(PANDAS + "t = df.groupby('k').head()\n", [], id="another-method"),
        pytest.param(PANDAS + "t = df.groupby('k').sum_x()\n", [], id="longer-method"),
        pytest.param(PANDAS + "t = df.sum()\n", [], id="no-groupby"),
        pytest.param(PANDAS + "t = df['v'].sum()\n", [], id="subscript-without-groupby"),
        pytest.param(PANDAS + "t = df.groupby_x('k').sum()\n", [], id="longer-groupby-name"),
        pytest.param("t = df.groupby('k').sum()\n", [], id="no-pandas-import"),
        pytest.param(PANDAS + "t = df.groupby('k').sum(\n", [], id="does-not-parse"),
    ],
)
def test_groupby(source: str, expected: list[str]) -> None:
    assert find_symbols("pandas.groupby", "etl/load.py", source) == expected


def test_a_groupby_matches_the_outer_call() -> None:
    source = PANDAS + "t = (\n    df.groupby('k')['v']\n    .sum()\n)\n"

    assert find_spans("pandas.groupby", "etl/load.py", source) == [(3, 4)]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(PANDAS + "m = pd.merge(a, b, on='k')\n", ["<module>"], id="function"),
        pytest.param(
            PANDAS + "def join(a, b):\n    return a.merge(b, on='k')\n", ["join"], id="method"
        ),
        pytest.param("from pandas import merge\nm = merge(a, b)\n", ["<module>"], id="from-import"),
        pytest.param(PANDAS + "m = pd.merge_asof(a, b)\n", [], id="another-function"),
        pytest.param(PANDAS + "m = pd.concat([a, b])\n", [], id="concat"),
        pytest.param(PANDAS + "m = a.join(b)\n", [], id="join-method"),
        pytest.param(PANDAS + "m = pd.merge\n", [], id="not-called"),
        pytest.param("m = pd.merge(a, b)\n", [], id="no-pandas-import"),
        pytest.param("import numpy\nm = merge(a, b)\n", [], id="another-import"),
        pytest.param(PANDAS + "m = pd.merge(a, b\n", [], id="does-not-parse"),
    ],
)
def test_merge(source: str, expected: list[str]) -> None:
    assert find_symbols("pandas.merge", "etl/load.py", source) == expected
