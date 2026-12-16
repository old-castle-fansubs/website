from oc_website.templatetags.illuminated import illuminated


def test_illuminated_splits_off_the_initial() -> None:
    html = illuminated("Releases")
    assert "img/initials/R.webp" in html
    assert "aria-label='Releases'" in html
    assert "<span aria-hidden='true'>eleases</span>" in html


def test_illuminated_uppercases_the_initial() -> None:
    assert "img/initials/A.webp" in illuminated("ai no Gakkou")


def test_illuminated_leaves_other_text_alone() -> None:
    assert illuminated("Ōkami") == "Ōkami"
    assert illuminated("2gether") == "2gether"


def test_illuminated_escapes_the_text() -> None:
    assert "<b>" not in illuminated("A<b>bad</b>")
