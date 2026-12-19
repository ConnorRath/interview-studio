from django import forms
from django.core.validators import FileExtensionValidator

from studio.documents import FILE_TYPES, MAX_MEGABYTES, read_document


class DocumentField(forms.FileField):
    """A file upload whose cleaned value is the document's text."""

    default_validators = [FileExtensionValidator(FILE_TYPES)]
    widget = forms.FileInput(attrs={"accept": ",".join(f".{kind}" for kind in FILE_TYPES)})

    def clean(self, data, initial=None) -> str:
        return read_document(super().clean(data, initial))


class ApplicationForm(forms.Form):
    resume = DocumentField(help_text=f"PDF, Word (.docx) or text file, up to {MAX_MEGABYTES} MB.")
    job = DocumentField(
        label="Job posting", help_text="Same file types. You can paste the posting into a text file."
    )
    notes = forms.CharField(
        label="Notes (optional)",
        help_text="Anything else the interviewer should know, such as a topic to focus on.",
        required=False,
        max_length=2000,
        widget=forms.Textarea(attrs={"rows": 4}),
    )
