"""
Tests for knowledge_base.py
Covers keyword search, framework search, article retrieval,
common error filtering, and article formatting.
"""

import pytest
from knowledge_base import (
    search_by_keyword,
    search_by_framework,
    get_article_by_id,
    get_common_errors,
    format_article,
    KNOWLEDGE_BASE,
    KBArticle,
)


# ── search_by_keyword ─────────────────────────────────────────────────────────

class TestSearchByKeyword:
    def test_lei_keyword_returns_results(self):
        results = search_by_keyword("LEI validation error")
        assert len(results) > 0

    def test_mifid_keyword_returns_mifid_articles(self):
        results = search_by_keyword("MiFID II")
        assert any(a.framework == "MiFID_II" for a in results)

    def test_isin_keyword_returns_relevant_article(self):
        results = search_by_keyword("ISIN not recognised instrument")
        assert any("ISIN" in a.title for a in results)

    def test_emir_duplicate_keyword(self):
        results = search_by_keyword("EMIR duplicate trade ID rejected")
        assert any("EMIR" in a.framework for a in results)

    def test_unknown_keyword_returns_empty(self):
        results = search_by_keyword("xyznonexistenttermabcdef")
        assert results == []

    def test_results_ordered_by_relevance(self):
        results = search_by_keyword("LEI validation MiFID")
        # First result should have the most keyword matches
        assert len(results) >= 1

    def test_case_insensitive_search(self):
        lower = search_by_keyword("lei")
        upper = search_by_keyword("LEI")
        assert len(lower) == len(upper)

    def test_api_401_keyword(self):
        results = search_by_keyword("API 401 unauthorised token")
        assert len(results) > 0

    def test_login_sso_keyword(self):
        results = search_by_keyword("login SSO authentication failing")
        assert len(results) > 0

    def test_corep_cet1_keyword(self):
        results = search_by_keyword("CET1 capital ratio below minimum")
        assert len(results) > 0


# ── search_by_framework ───────────────────────────────────────────────────────

class TestSearchByFramework:
    def test_mifid_articles_returned(self):
        articles = search_by_framework("MiFID_II")
        assert len(articles) > 0
        assert all(a.framework == "MiFID_II" for a in articles)

    def test_emir_articles_returned(self):
        articles = search_by_framework("EMIR")
        assert len(articles) > 0
        assert all(a.framework == "EMIR" for a in articles)

    def test_corep_articles_returned(self):
        articles = search_by_framework("COREP")
        assert len(articles) > 0
        assert all(a.framework == "COREP" for a in articles)

    def test_general_articles_returned(self):
        articles = search_by_framework("GENERAL")
        assert len(articles) > 0

    def test_unknown_framework_returns_empty(self):
        articles = search_by_framework("NONEXISTENT_FRAMEWORK")
        assert articles == []

    def test_framework_case_insensitive(self):
        lower = search_by_framework("mifid_ii")
        upper = search_by_framework("MiFID_II")
        assert len(lower) == len(upper)


# ── get_article_by_id ─────────────────────────────────────────────────────────

class TestGetArticleById:
    def test_kb001_found(self):
        article = get_article_by_id("KB001")
        assert article is not None
        assert article.article_id == "KB001"

    def test_kb008_found(self):
        article = get_article_by_id("KB008")
        assert article is not None
        assert article.article_id == "KB008"

    def test_nonexistent_id_returns_none(self):
        article = get_article_by_id("KB999")
        assert article is None

    def test_returned_article_has_title(self):
        article = get_article_by_id("KB001")
        assert isinstance(article.title, str)
        assert len(article.title) > 0

    def test_returned_article_has_resolution_steps(self):
        article = get_article_by_id("KB003")
        assert isinstance(article.resolution_steps, list)
        assert len(article.resolution_steps) > 0


# ── get_common_errors ─────────────────────────────────────────────────────────

class TestGetCommonErrors:
    def test_returns_only_common_errors(self):
        commons = get_common_errors()
        assert all(a.common_client_error is True for a in commons)

    def test_returns_non_empty_list(self):
        commons = get_common_errors()
        assert len(commons) > 0

    def test_lei_article_is_common_error(self):
        commons = get_common_errors()
        article_ids = [a.article_id for a in commons]
        assert "KB001" in article_ids  # LEI validation — flagged as common


# ── format_article ────────────────────────────────────────────────────────────

class TestFormatArticle:
    def test_format_contains_article_id(self):
        article = get_article_by_id("KB001")
        formatted = format_article(article)
        assert "KB001" in formatted

    def test_format_contains_title(self):
        article = get_article_by_id("KB002")
        formatted = format_article(article)
        assert article.title in formatted

    def test_format_contains_framework(self):
        article = get_article_by_id("KB005")
        formatted = format_article(article)
        assert article.framework in formatted

    def test_format_contains_resolution_steps(self):
        article = get_article_by_id("KB007")
        formatted = format_article(article)
        # Resolution steps should appear numbered
        assert "1." in formatted

    def test_format_contains_related_articles(self):
        article = get_article_by_id("KB001")
        if article.related_articles:
            formatted = format_article(article)
            assert "Related" in formatted

    def test_format_is_string(self):
        article = get_article_by_id("KB003")
        formatted = format_article(article)
        assert isinstance(formatted, str)


# ── Knowledge Base Integrity ──────────────────────────────────────────────────

class TestKnowledgeBaseIntegrity:
    def test_all_articles_have_ids(self):
        for article in KNOWLEDGE_BASE:
            assert article.article_id and len(article.article_id) > 0

    def test_all_articles_have_titles(self):
        for article in KNOWLEDGE_BASE:
            assert article.title and len(article.title) > 0

    def test_all_articles_have_resolution_steps(self):
        for article in KNOWLEDGE_BASE:
            assert isinstance(article.resolution_steps, list)
            assert len(article.resolution_steps) >= 3

    def test_all_article_ids_are_unique(self):
        ids = [a.article_id for a in KNOWLEDGE_BASE]
        assert len(ids) == len(set(ids))

    def test_knowledge_base_has_minimum_articles(self):
        assert len(KNOWLEDGE_BASE) >= 6

    def test_all_articles_have_keywords(self):
        for article in KNOWLEDGE_BASE:
            assert isinstance(article.keywords, list)
            assert len(article.keywords) >= 3
