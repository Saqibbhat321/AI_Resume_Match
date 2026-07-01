"""Resume parsing: turn an uploaded file into plain text.

Supports PDF (pdfplumber), DOCX (python-docx), and plain text. Heavy libraries
are imported lazily inside each function so importing this module stays cheap
and tests don't need those libraries unless they exercise that path.
"""

from __future__ import annotations

import os


class ResumeParser:
    """Extract plain text from resume files of common formats."""

    SUPPORTED_EXTENSIONS = (".pdf", ".docx", ".txt")

    @classmethod
    def parse(cls, file_path: str) -> str:
        """Parse ``file_path`` into text based on its extension.

        Raises:
            ValueError: If the file extension is not supported.
        """
        extension = os.path.splitext(file_path)[1].lower()

        if extension == ".pdf":
            return cls._parse_pdf(file_path)
        if extension == ".docx":
            return cls._parse_docx(file_path)
        if extension == ".txt":
            return cls._parse_txt(file_path)

        raise ValueError(
            f"Unsupported file type '{extension}'. "
            f"Supported: {', '.join(cls.SUPPORTED_EXTENSIONS)}."
        )

    @staticmethod
    def _parse_pdf(file_path: str) -> str:
        import pdfplumber

        parts: list[str] = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    parts.append(text)
        return "\n".join(parts).strip()

    @staticmethod
    def _parse_docx(file_path: str) -> str:
        from docx import Document

        document = Document(file_path)
        return "\n".join(p.text for p in document.paragraphs).strip()

    @staticmethod
    def _parse_txt(file_path: str) -> str:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as handle:
            return handle.read().strip()
