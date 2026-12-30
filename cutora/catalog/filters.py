import django_filters

from .models import Hairstyle


class HairstyleFilter(django_filters.FilterSet):
    category = django_filters.UUIDFilter(field_name="category_id")
    length = django_filters.ChoiceFilter(choices=Hairstyle.Length.choices)
    maintenance = django_filters.ChoiceFilter(choices=Hairstyle.Maintenance.choices)
    hair_type = django_filters.CharFilter(method="filter_hair_type")
    q = django_filters.CharFilter(method="filter_search")
    sort = django_filters.OrderingFilter(
        fields=(
            ("created_at", "newest"),
        ),
    )

    class Meta:
        model = Hairstyle
        fields = ["category", "length", "maintenance"]

    def filter_hair_type(self, queryset, name, value):
        return queryset.filter(hair_types__contains=[value])

    def filter_search(self, queryset, name, value):
        return queryset.filter(name__icontains=value)
