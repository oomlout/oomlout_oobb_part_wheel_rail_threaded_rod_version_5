"""Logical page order for the multipart OOBB PDF, manifest and HTML viewer."""


def page_plan(**kwargs):
    kwargs.setdefault("steps_per_page", 4)
    kwargs.setdefault("signature_pages", 4)
    kwargs.setdefault("summary_step", True)
    kwargs.setdefault("cut_sheet_count", 0)
    sheet_count = kwargs["cut_sheet_count"]
    if type(sheet_count) is not int or sheet_count < 0:
        raise ValueError("cut_sheet_count must be a nonnegative integer")
    step_count = kwargs["step_count"]
    per_page = kwargs["steps_per_page"]

    pages = []
    pages.append({"kind": "cover"})
    pages.append({"kind": "details"})
    pages.append({"kind": "parts"})
    if sheet_count:
        pages.append({"kind": "cut_list"})
        for number in range(1, sheet_count + 1):
            pages.append({"kind": "cut_sheet", "number": number})
    for first in range(0, step_count, per_page):
        pages.append({"kind": "instructions", "group": first // per_page})
    if kwargs["summary_step"]:
        pages.append({"kind": "summary", "number": step_count + 1})

    # Reserve the final sheet face for the back cover.
    for index in range(-(len(pages) + 1) % kwargs["signature_pages"]):
        if index % 2 == 0:
            pages.append({"kind": "spacer", "title": "Build notes", "ruling": "lines"})
        else:
            pages.append({"kind": "spacer", "title": "Sketches", "ruling": "dots"})
    pages.append({"kind": "back"})
    return pages
