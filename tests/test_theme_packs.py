from unittest.mock import AsyncMock, patch

from custom_components.hats_lite import theme_api
from custom_components.hats_lite.theme_fetch import fetch_theme_yaml

from tests.test_theme_fetch import Resp, Session

LISTING = "https://data.jsdelivr.com/v1/packages/gh/a/b@abc1234?structure=flat"
RAW = "https://raw.githubusercontent.com/a/b/abc1234/"


def _listing(*names):
    return Resp(payload={"files": [{"name": f"/{name}"} for name in names]})


async def test_the_other_files_of_a_pack_come_with_the_main_one():
    session = Session(
        {
            LISTING: _listing("themes/b.yaml", "themes/b%20dark.yaml", "themes/config.yaml", "other.yaml"),
            f"{RAW}themes/b.yaml": Resp(body=b"B:\n  a: b\n"),
            f"{RAW}themes/b%2520dark.yaml": Resp(body=b"B Dark:\n  a: c\n"),
        }
    )
    text = await fetch_theme_yaml(session, "a/b", "abc1234")
    assert text.startswith("B:")
    assert text.siblings == ("B Dark:\n  a: c\n",)


async def test_a_sibling_that_cannot_be_fetched_is_left_out():
    session = Session(
        {
            LISTING: _listing("themes/b.yaml", "themes/gone.yaml"),
            f"{RAW}themes/b.yaml": Resp(body=b"B:\n  a: b\n"),
            f"{RAW}themes/gone.yaml": Resp(status=404),
        }
    )
    assert getattr(await fetch_theme_yaml(session, "a/b", "abc1234"), "siblings", ()) == ()


async def test_files_outside_the_themes_folder_are_not_merged():
    session = Session(
        {
            LISTING: _listing("b.yaml", "extra.yaml"),
            f"{RAW}b.yaml": Resp(body=b"B:\n  a: b\n"),
        }
    )
    assert getattr(await fetch_theme_yaml(session, "a/b", "abc1234"), "siblings", ()) == ()
    assert len(session.urls) == 2


def test_merged_themes_keep_the_main_file_first_and_skip_broken_siblings():
    themes = theme_api.parse_pack(
        "B:\n  primary-color: red\n",
        ("B Dark:\n  primary-color: black\n", "{{{", "B:\n  primary-color: blue\n"),
    )
    assert list(themes) == ["B", "B Dark"]
    assert themes["B"]["vars"]["primary-color"] == "red"
