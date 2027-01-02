"""Review scorecard and disclosed US Associates product links."""
import re
from research import esc

TAG = 'vikinglegacya-20'
SHORT_LINKS = {'659880860X': 'https://link.amazon/B0fpAmFXK'}
DISCLOSURE = 'As an Amazon Associate I earn from qualifying purchases.'
CRITERIA = ('Historical accuracy', 'Source transparency', 'Readability', 'Engagement', 'Usefulness')

def product_link(asin):
    if not isinstance(asin,str) or not re.fullmatch('[A-Z0-9]{10}',asin):
        raise ValueError('Supply a verified 10-character Amazon ASIN for this edition')
    return SHORT_LINKS.get(asin, f'https://www.amazon.com/dp/{asin}/ref=nosim?tag={TAG}')

def render(body, book):
    link = product_link(book.get('asin'))
    ratings = book['ratings']
    if len(ratings)!=len(CRITERIA) or any(type(n) is not int or not 1<=n<=5 or not reason.strip() for n,reason in ratings):
        raise ValueError('Each review requires five explained scores from 1 to 5')
    score = sum(n for n,_ in ratings)/len(ratings)
    details = ''.join(f'<p><strong>{label} · {n}/5</strong><br>{esc(reason)}</p>'
                      for label,(n,reason) in zip(CRITERIA,ratings))
    offer = (f'<aside class="source-note" aria-label="Book edition and affiliate link">'
             f'<p><strong>{esc(book["edition"])}</strong></p><p>{esc(book["scope"])}</p>'
             f'<p id="affiliate-disclosure">{DISCLOSURE} We may receive a commission if you buy through this link.</p>'
             f'<a class="button button-primary" href="{esc(link)}" rel="sponsored nofollow" aria-describedby="affiliate-disclosure">View on Amazon ↗</a></aside>')
    card = (f'<section class="source-note"><div class="eyebrow">Viking Legacy &amp; Lore</div>'
            f'<h2>Our assessment · {score:.1f}/5</h2><p>{esc(book["scope"])}</p>{details}'
            '<p>Each category carries equal weight. A 3 is solid, a 4 is very good and a 5 is exceptional.</p></section>')
    return body.replace('</header>', '</header>'+offer,1).replace('<section class="source-note"><h2>Footnotes',card+'<section class="source-note"><h2>Footnotes',1)
