from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from pptx import Presentation
from pptx.enum.text import MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Pt
import re

from .models import Slide


@dataclass(slots=True)
class PowerPointGenerator:
    """Utility responsible for producing the final PowerPoint deck."""

    template_path: Path

    def generate(
        self,
        slides: Sequence[Slide],
        intro: str,
        conclusion: str,
        output_path: Path | str,
    ) -> Path:
        presentation = Presentation(self.template_path)

        self._add_title_slide(presentation, "Introduction", intro)
        for slide in slides:
            self._add_content_slide(presentation, slide)
        self._add_title_slide(presentation, "Conclusion", conclusion)
        self._add_references_slide(presentation, slides)

        output_path = Path(output_path).resolve()
        presentation.save(output_path.as_posix())
        return output_path

    @staticmethod
    def _add_title_slide(presentation: Presentation, title: str, body: str) -> None:
        slide = presentation.slides.add_slide(presentation.slide_layouts[0])
        slide.shapes.title.text_frame.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
        slide.shapes.title.text = title
        if len(slide.placeholders) > 1:
            text_frame = slide.placeholders[1].text_frame
            _write_rich_text(text_frame, body, base_pt=12)

    @staticmethod
    def _add_content_slide(presentation: Presentation, slide_data: Slide) -> None:
        slide = presentation.slides.add_slide(presentation.slide_layouts[1])

        title_frame = slide.shapes.title.text_frame
        title_frame.clear()
        title_run = title_frame.paragraphs[0].add_run()
        title_run.text = slide_data.name
        title_run.font.size = Pt(36)
        title_frame.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE

        body_frame = slide.placeholders[1].text_frame
        _write_rich_text(body_frame, slide_data.content, base_pt=12)

    @staticmethod
    def _add_references_slide(
        presentation: Presentation,
        slides: Iterable[Slide],
    ) -> None:
        references: list[str] = []
        seen: set[str] = set()
        for slide in slides:
            for source in slide.sources:
                source = source.strip()
                if source and source not in seen:
                    seen.add(source)
                    references.append(source)

        if not references:
            return

        slide = presentation.slides.add_slide(presentation.slide_layouts[1])
        slide.shapes.title.text = "References"
        slide.shapes.title.text_frame.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE

        text_frame = slide.placeholders[1].text_frame
        text_frame.clear()
        text_frame.word_wrap = True
        text_frame.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE

        for index, reference in enumerate(references):
            paragraph = text_frame.paragraphs[0] if index == 0 else text_frame.add_paragraph()
            paragraph.alignment = PP_ALIGN.LEFT
            run = paragraph.add_run()
            run.text = reference
            run.font.size = Pt(12)


def _write_rich_text(text_frame, content: str, base_pt: int) -> None:
    """Write markdown-inspired content while preserving bold markers."""
    text_frame.clear()
    first = True
    for raw_line in content.splitlines():
        paragraph = text_frame.paragraphs[0] if first else text_frame.add_paragraph()
        first = False
        paragraph.alignment = PP_ALIGN.LEFT

        line = raw_line.rstrip()
        if line.strip().startswith("- "):
            line = line.strip()[2:]
        elif line.strip().startswith("• "):
            line = line.strip()[2:]

        parts = re.split(r"(\*\*[^*]+\*\*)", line)
        parts = parts or [""]

        for part in parts:
            if not part:
                continue
            run = paragraph.add_run()
            if part.startswith("**") and part.endswith("**"):
                run.text = part[2:-2]
                run.font.bold = True
            else:
                run.text = part
            run.font.size = Pt(base_pt)

    _apply_autofit(text_frame, base_pt)


def _apply_autofit(text_frame, base_pt: int) -> None:
    """Enable wrap + shrink-to-fit on a TextFrame."""
    text_frame.word_wrap = True
    text_frame.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    for paragraph in text_frame.paragraphs:
        for run in paragraph.runs:
            run.font.size = Pt(base_pt)


__all__ = ["PowerPointGenerator"]

