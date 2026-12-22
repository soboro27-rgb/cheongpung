import io
from fastapi import Request
from fastapi.templating import Jinja2Templates
from PIL import Image, ImageOps
from . import config
from .i18n import tr, spec_label, SPEC_FIELDS
from .models import LANGS

templates = Jinja2Templates(directory=str(config.BASE / "templates"))
templates.env.filters["won"] = lambda n: "{:,}".format(n) if n is not None else ""


def get_lang(request: Request, user=None):
    c = request.cookies.get("lang")
    if c in LANGS:
        return c
    if user and user.lang in LANGS:
        return user.lang
    return "ko"


def render(request: Request, name: str, user=None, **ctx):
    lang = get_lang(request, user)
    flash = request.session.pop("flash", None)
    ctx.update(request=request, user=user, lang=lang, flash=flash,
               t=lambda k: tr(k, lang), spec_label=spec_label, SPEC_FIELDS=SPEC_FIELDS,
               site_name=config.SITE_NAME, tr=tr)
    return templates.TemplateResponse(request, name, ctx)


def flash(request: Request, key: str):
    request.session["flash"] = key


def make_photo(data: bytes):
    """업로드 사진을 (본 이미지 1600px, 썸네일 320px) JPEG 바이트로 만든다. DB 에 저장(Render 디스크는 재배포 때 사라짐)."""
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    out = []
    for size, q in ((1600, 82), (320, 78)):
        c = im.copy()
        c.thumbnail((size, size))
        b = io.BytesIO()
        c.save(b, "JPEG", quality=q)
        out.append(b.getvalue())
    return out[0], out[1]
