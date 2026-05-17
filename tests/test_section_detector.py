"""Tests for section detection."""

from research_butler.parsing.section_detector import detect_sections


class TestDetectSections:
    """Tests for the detect_sections function."""

    def test_numbered_headings(self) -> None:
        """Detects numbered section headings like '1. Introduction'."""
        text = """
1. Introduction

This paper addresses the problem of X.

2. Related Work

Previous approaches have focused on Y.

3. Method

We propose a new method Z.
"""
        sections = detect_sections(text, "doc_001")

        assert len(sections) >= 3
        assert any("Introduction" in s.title for s in sections)
        assert any("Method" in s.title for s in sections)

    def test_standalone_keywords(self) -> None:
        """Detects standalone keyword headings like 'Abstract'."""
        text = """Abstract

This is the abstract of the paper.

Introduction

This paper introduces a novel approach.

Conclusion

We have shown that our method works.
"""
        sections = detect_sections(text, "doc_002")

        assert len(sections) >= 2
        titles = [s.title.lower() for s in sections]
        assert any("abstract" in t for t in titles)

    def test_no_headings_returns_single_section(self) -> None:
        """Returns a single 'Full Document' section when no headings are found."""
        text = "This is a document with no clear section headings. " * 20

        sections = detect_sections(text, "doc_003")

        assert len(sections) == 1
        assert sections[0].title == "Full Document"
        assert sections[0].document_id == "doc_003"

    def test_section_order_is_sequential(self) -> None:
        """Section order values are sequential starting from 0."""
        text = """
1. First Section

Content here.

2. Second Section

More content.

3. Third Section

Even more content.
"""
        sections = detect_sections(text, "doc_004")

        for i, section in enumerate(sections):
            assert section.order == i

    def test_section_text_includes_content(self) -> None:
        """Each section's text includes the content between headings."""
        text = """
1. Introduction

This is the introduction content with important details.

2. Method

This describes the methodology used.
"""
        sections = detect_sections(text, "doc_005")

        intro = next((s for s in sections if "Introduction" in s.title), None)
        assert intro is not None
        assert "important details" in intro.text
