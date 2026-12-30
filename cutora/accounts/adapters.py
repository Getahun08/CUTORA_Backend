import json

from allauth.account.adapter import DefaultAccountAdapter


class CutoraAccountAdapter(DefaultAccountAdapter):
    """Persist the ``name`` the SPA sends at signup.

    allauth assumes ``first_name``/``last_name``; the CUTORA User model has a
    single required ``name`` column instead. Headless signup therefore never
    populates it, which would leave every self-registered account with a blank
    name (the avatar and every "signed in as" label read from it). Pull it off
    the validated form when present, otherwise off the raw JSON payload.
    """

    def save_user(self, request, user, form, commit=True):
        user = super().save_user(request, user, form, commit=False)

        cleaned = getattr(form, "cleaned_data", None) or {}
        name = (cleaned.get("name") or "").strip()

        if not name:
            # allauth's headless view has already read and cached request.body,
            # so this does not consume the stream a second time.
            try:
                payload = json.loads((request.body or b"{}").decode("utf-8"))
                name = (payload.get("name") or "").strip()
            except (ValueError, AttributeError, UnicodeDecodeError):
                name = ""

        # Never leave it blank: the column is NOT NULL and the UI renders it.
        user.name = name[:255] or user.email.split("@")[0]

        if commit:
            user.save()
        return user
