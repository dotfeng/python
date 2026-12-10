def word_count(text: str) -> dict[str, int]:
    words = text.split()
    word_count = {}
    for word in words:
        if word in word_count:
            word_count[word] += 1
        else:
            word_count[word] = 1
    return sorted(word_count.items(), key=lambda x: x[1], reverse=True)


def value_level(value: int) -> str:
    match value:
        case value if value > 90:
            return "A"
        case value if value > 80:
            return "B"
        case value if value > 70:
            return "C"
        case _:
            return "D"


print(word_count("the cat the dog the bird dog"))
print([value_level(v) for v in [95, 90, 85, 80, 75, 70, 10]])
