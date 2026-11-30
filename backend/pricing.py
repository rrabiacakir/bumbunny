"""Pure decimal pricing logic shared by bulk preview and apply."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

def bulk_prices(rows, percent):
    if not isinstance(percent,(str,int,float)) or isinstance(percent,bool):
        raise ValueError('Invalid percentage.')
    try:
        rate=Decimal(str(percent))
        if not rate.is_finite() or not Decimal('-90') <= rate <= Decimal('100') or rate == 0:
            raise ValueError('Percentage must be between -90 and 100, excluding zero.')
        result=[]
        for row in rows:
            old=Decimal(str(row['price']))
            new=(old*(1+rate/100)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
            if not 0 <= new <= Decimal('9999.99'):
                raise ValueError('A resulting price is out of range.')
            result.append({'id':row['id'],'name':row['name'],'label':row['label'],'old':str(old.quantize(Decimal('.01'))),'new':str(new)})
        return result
    except InvalidOperation:
        raise ValueError('Invalid percentage.') from None
