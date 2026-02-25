"""
corrector.py - AI Text Correction Engine
=========================================
Uses TextBlob for spelling correction.
Tries language_tool_python for grammar (requires Java).
Falls back gracefully to TextBlob-only if Java is missing.
"""

from textblob import TextBlob
import difflib
import re

# Try importing language_tool_python – it needs a Java runtime.
# If Java isn't installed we silently fall back to TextBlob only.
try:
    import language_tool_python
    _LANG_TOOL_AVAILABLE = True
except Exception:
    _LANG_TOOL_AVAILABLE = False


class TextCorrector:
    """Main class that handles all text correction logic."""

    def __init__(self):
        self.grammar_tool = None
        if _LANG_TOOL_AVAILABLE:
            try:
                self.grammar_tool = language_tool_python.LanguageTool('en-US')
                print("   ✔ LanguageTool loaded (grammar + spelling)")
            except Exception as e:
                print(f"   ⚠ LanguageTool unavailable ({e}) – using TextBlob only")
        else:
            print("   ⚠ language_tool_python not usable (Java missing?) – using TextBlob only")

    # ------------------------------------------------------------------ #
    #  Public API                                                         #
    # ------------------------------------------------------------------ #

    def correct(self, text: str) -> dict:
        """
        Run full correction pipeline on the input text.

        Returns a dict with:
            - corrected_text  : cleaned-up string
            - original_text   : the raw input
            - num_corrections : total number of changes
            - changes         : list of {original, corrected, type} dicts
            - html_diff       : inline HTML diff
        """
        if not text or not text.strip():
            return {
                "corrected_text": "",
                "original_text": "",
                "num_corrections": 0,
                "changes": [],
                "html_diff": "",
            }

        # Step 1 – Spelling correction via TextBlob
        blob = TextBlob(text)
        spelling_corrected = str(blob.correct())

        # Step 2 – Grammar correction via LanguageTool (if available)
        if self.grammar_tool:
            try:
                matches = self.grammar_tool.check(spelling_corrected)
                grammar_corrected = language_tool_python.utils.correct(
                    spelling_corrected, matches
                )
            except Exception:
                grammar_corrected = spelling_corrected
        else:
            # Fallback: basic punctuation / capitalisation fixes
            grammar_corrected = self._basic_grammar_fix(spelling_corrected)

        # Step 3 – Build a list of individual changes
        changes = self._find_changes(text, grammar_corrected)

        # Step 4 – Create an HTML diff for the highlighted view
        html_diff = self._make_html_diff(text, grammar_corrected)

        return {
            "corrected_text": grammar_corrected,
            "original_text": text,
            "num_corrections": len(changes),
            "changes": changes,
            "html_diff": html_diff,
        }

    # ------------------------------------------------------------------ #
    #  Private helpers                                                    #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _basic_grammar_fix(text: str) -> str:
        """
        Lightweight rule-based grammar tidy-up used when LanguageTool
        is not available. Handles capitalisation & common spacing issues.
        """
        # Capitalise first letter of each sentence
        text = re.sub(
            r'((?:^|[.!?]\s+))([a-z])',
            lambda m: m.group(1) + m.group(2).upper(),
            text,
        )
        # Remove double spaces
        text = re.sub(r'  +', ' ', text)
        # Ensure space after punctuation
        text = re.sub(r'([.!?,;:])([A-Za-z])', r'\1 \2', text)
        return text.strip()

    @staticmethod
    def _find_changes(original: str, corrected: str) -> list:
        """Compare words between original and corrected text and return diffs."""
        orig_words = original.split()
        corr_words = corrected.split()
        matcher = difflib.SequenceMatcher(None, orig_words, corr_words)

        changes = []
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "replace":
                changes.append({
                    "original": " ".join(orig_words[i1:i2]),
                    "corrected": " ".join(corr_words[j1:j2]),
                    "type": "replacement",
                })
            elif tag == "insert":
                changes.append({
                    "original": "",
                    "corrected": " ".join(corr_words[j1:j2]),
                    "type": "insertion",
                })
            elif tag == "delete":
                changes.append({
                    "original": " ".join(orig_words[i1:i2]),
                    "corrected": "",
                    "type": "deletion",
                })
        return changes

    @staticmethod
    def _make_html_diff(original: str, corrected: str) -> str:
        """Return an inline HTML diff highlighting every change."""
        orig_words = original.split()
        corr_words = corrected.split()
        matcher = difflib.SequenceMatcher(None, orig_words, corr_words)

        html_parts = []
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                html_parts.append(" ".join(orig_words[i1:i2]))
            elif tag == "replace":
                old = " ".join(orig_words[i1:i2])
                new = " ".join(corr_words[j1:j2])
                html_parts.append(
                    f'<span class="diff-removed">{old}</span> '
                    f'<span class="diff-added">{new}</span>'
                )
            elif tag == "insert":
                new = " ".join(corr_words[j1:j2])
                html_parts.append(f'<span class="diff-added">{new}</span>')
            elif tag == "delete":
                old = " ".join(orig_words[i1:i2])
                html_parts.append(f'<span class="diff-removed">{old}</span>')

        return " ".join(html_parts)
