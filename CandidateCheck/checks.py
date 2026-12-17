"""Practical demo rules for Indian mobile numbers and postal addresses."""
import re
import unicodedata

def distance(a, b):
    # Each row holds edit costs for one more character of a.
    row = list(range(len(b)+1))
    for i, x in enumerate(a, 1):
        new = [i]
        for j, y in enumerate(b, 1):
            new.append(min(row[j]+1, new[-1]+1, row[j-1]+(x != y)))
        row = new
    return row[-1]

def check(field, raw):
    value = (raw or "").strip()
    if value.lower() in {"", "none", "null", "n/a", "unknown", "-"}:
        return "Missing", "No value on file"
    if field == "name":
        if not any(c.isalpha() for c in value) or not all(
            c.isalpha() or unicodedata.category(c).startswith("M") or c in " .-'’"
            for c in value):
            return "Invalid", "Check the characters in your name"
        if re.fullmatch(r"(.)\1{3,}|test|asdf|h+i+", value.lower()):
            return "Unusual", "Please confirm the spelling"
    elif field == "email":
        if value.count("@") != 1 or len(value)>254:
            return "Invalid", "Expected one @ and a domain"
        local, domain = value.lower().split("@")
        parts = domain.split(".")
        if (not re.fullmatch(r"[a-z0-9_+.%'-]{1,64}",local)
            or local.startswith(".") or local.endswith(".") or ".." in local
            or len(parts)<2 or not re.fullmatch("[a-z]{2,63}",parts[-1])
            or any(not re.fullmatch("[a-z0-9-]{1,63}",p) or p.startswith("-")
                   or p.endswith("-") for p in parts)):
            return "Invalid", "Check the email format"
        common = ["gmail.com","yahoo.com","outlook.com","hotmail.com"]
        if domain not in common:
            for d in common:
                if distance(domain,d)==1 or domain=="gmial.com" and d=="gmail.com":
                    return "Unusual", f"Similar to {d}. Please check the spelling"
    elif field == "phone":
        digits = re.sub(r"[ ()-]", "", value).removeprefix("+91")
        if not re.fullmatch("[6-9][0-9]{9}",digits):
            return "Invalid", "Expected a 10-digit Indian mobile number"
        if len(set(digits))==1:
            return "Unusual", "All digits are identical"
    elif field == "address":
        if not re.search(r"\b[1-9][0-9]{5}$",value):
            return "Incomplete", "End with a six-digit PIN code"
        parts = [p.strip() for p in value[:-6].strip(" ,").split(",")]
        if len(parts)<3 or not all(parts) or any(not any(c.isalpha() for c in p) for p in parts[-2:]):
            return "Incomplete", "Separate street or locality, city and state with commas"
    else:
        raise ValueError(field)
    return "Valid", "Passed format checks"
