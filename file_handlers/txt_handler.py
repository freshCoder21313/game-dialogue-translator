async def process_txt_file(content: str, translator, cache, target_lang: str, dry_run: bool) -> str:
    if not content.strip():
        return content
    if cache:
        cached = cache.get(content, target_lang)
    else:
        cached = None
    if cached is not None:
        return cached
    if dry_run:
        return content
    out = await translator.translate(content, target_lang)
    if cache:
        cache.put(content, target_lang, out)
    return out
