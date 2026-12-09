"""QR-code rendering helper."""
import base64
import io
import html

def qr_html(url):
    try:
        import qrcode
        image = qrcode.make(url)
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        return "<img class='qr' src='data:image/png;base64,{}' alt='Certificate verification QR'>".format(encoded)
    except ImportError:
        safe_url = html.escape(url, quote=True)
        return "<p class='warn'>Install qrcode[pil] to display a QR image. Verification link: " \
               "<a href='{0}'>{0}</a></p>".format(safe_url)
