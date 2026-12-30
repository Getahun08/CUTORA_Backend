from urllib.parse import parse_qs, urlparse

from rest_framework.pagination import CursorPagination
from rest_framework.response import Response

# Timestamp-ish fields to fall back on, most preferred first. Cursor pagination
# needs a stable, monotonic ordering; these are the "created" columns actually
# used across the CUTORA models (TimestampedModel.created_at, AuditLog.at,
# User.date_joined).
_FALLBACK_ORDER_FIELDS = ("created_at", "at", "date_joined")


class StandardCursorPagination(CursorPagination):
    """Cursor pagination that emits the documented CUTORA envelope.

    Two things differ from plain DRF ``CursorPagination``:

    1. **Response shape.** DRF returns ``{next, previous, results}`` where
       ``next``/``previous`` are absolute URLs. The API contract (and the web
       client) expects ``{results, next_cursor, previous_cursor, count}`` with
       bare cursor tokens that can be handed straight back as ``?cursor=``.

    2. **Ordering.** DRF applies a single hard-coded ``ordering`` to every
       queryset. Not every model has ``created_at`` — ``AuditLog`` orders by
       ``at`` and ``User`` by ``date_joined`` — so a fixed value raised
       ``FieldError`` on those endpoints. ``get_ordering`` now validates the
       requested ordering against the model and falls back to a field that
       exists.
    """

    page_size = 20
    max_page_size = 100
    page_size_query_param = "page_size"
    ordering = "-created_at"

    # ------------------------------------------------------------------ #
    # Ordering
    # ------------------------------------------------------------------ #

    @staticmethod
    def _model_field_names(queryset):
        try:
            return {f.name for f in queryset.model._meta.get_fields()}
        except AttributeError:
            return set()

    @classmethod
    def _is_valid_ordering(cls, queryset, ordering):
        """True when every term in ``ordering`` resolves on the model."""
        if not ordering:
            return False
        names = cls._model_field_names(queryset)
        if not names:
            return False
        for term in ordering:
            root = term.lstrip("-").split("__", 1)[0]
            if root != "pk" and root not in names:
                return False
        return True

    @classmethod
    def _fallback_ordering(cls, queryset):
        names = cls._model_field_names(queryset)

        # 1. Whatever the view/queryset already asked for.
        existing = getattr(queryset.query, "order_by", None)
        if existing and cls._is_valid_ordering(queryset, tuple(existing)):
            return tuple(existing)

        # 2. The model's own Meta.ordering.
        meta_ordering = getattr(queryset.model._meta, "ordering", None)
        if meta_ordering and cls._is_valid_ordering(queryset, tuple(meta_ordering)):
            return tuple(meta_ordering)

        # 3. First timestamp column the model actually has.
        for field in _FALLBACK_ORDER_FIELDS:
            if field in names:
                return (f"-{field}",)

        # 4. Always-present last resort.
        return ("-pk",)

    def get_ordering(self, request, queryset, view):
        try:
            ordering = super().get_ordering(request, queryset, view)
        except (AssertionError, AttributeError):
            ordering = None

        if self._is_valid_ordering(queryset, ordering):
            return ordering
        return self._fallback_ordering(queryset)

    # ------------------------------------------------------------------ #
    # Response envelope
    # ------------------------------------------------------------------ #

    def paginate_queryset(self, queryset, request, view=None):
        # CursorPagination deliberately skips COUNT(*). The contract exposes
        # `count`, so take it here, before the queryset is sliced.
        try:
            self._count = queryset.count()
        except (AttributeError, TypeError):
            self._count = None
        return super().paginate_queryset(queryset, request, view)

    def _cursor_from_url(self, url):
        """Pull the bare cursor token out of a DRF pagination URL."""
        if not url:
            return None
        query = parse_qs(urlparse(url).query)
        values = query.get(self.cursor_query_param)
        return values[0] if values else None

    def get_paginated_response(self, data):
        return Response(
            {
                "results": data,
                "next_cursor": self._cursor_from_url(self.get_next_link()),
                "previous_cursor": self._cursor_from_url(self.get_previous_link()),
                "count": getattr(self, "_count", None),
            }
        )

    def get_paginated_response_schema(self, schema):
        return {
            "type": "object",
            "required": ["results", "next_cursor", "previous_cursor", "count"],
            "properties": {
                "results": schema,
                "next_cursor": {
                    "type": "string",
                    "nullable": True,
                    "description": "Pass back as ?cursor= to fetch the next page.",
                    "example": "cD0yMDI2LTEyLTI3",
                },
                "previous_cursor": {
                    "type": "string",
                    "nullable": True,
                    "description": "Pass back as ?cursor= to fetch the previous page.",
                },
                "count": {
                    "type": "integer",
                    "nullable": True,
                    "description": "Total rows matching the query, ignoring pagination.",
                    "example": 123,
                },
            },
        }
