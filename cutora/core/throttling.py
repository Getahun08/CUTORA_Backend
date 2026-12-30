from rest_framework.throttling import UserRateThrottle, AnonRateThrottle


class DefaultRateThrottle(UserRateThrottle):
    scope = "default"


class LoginRateThrottle(AnonRateThrottle):
    scope = "login"


class SignupRateThrottle(AnonRateThrottle):
    scope = "signup"


class AISubmitRateThrottle(UserRateThrottle):
    scope = "ai_submit"


class OrderCreateRateThrottle(UserRateThrottle):
    scope = "order_create"
