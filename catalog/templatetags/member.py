"""회원가와 할인율을 계산하는 곳. 목록, 상세, 장바구니, 주문, 헤더 배너가 모두 여기서 가져다 쓴다.

    {% load member %}
    {{ product.price|member_price:member_tier|won }}
    {{ member_tier|member_rate }}
"""

from django import template
from django.conf import settings

register = template.Library()


@register.filter
def member_rate(tier):
    """회원 등급의 할인율(%). 할인율은 설정에서 이 한 곳에서만 읽는다."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


@register.filter
def member_price(price, tier):
    """정가와 회원 등급으로 회원가(원)를 계산한다."""
    discounted = price * (100 - member_rate(tier)) // 100
    return discounted - discounted % 10  # 10원 미만 버림
