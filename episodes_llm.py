import requests
import json
import re
from lxml import html
from openai import OpenAI


def read_episode(episode_file: str, index: int) -> str:
    """Read episode URL from a JSON file.

    Args:
        episode_file: Path to the JSON file containing episode URLs.
        index: Integer index of the episode to retrieve.

    Returns:
        str: The URI/URL of the specified episode.
    """
    with open(f"./{episode_file}", "r") as f:
        urls = json.load(f)

    uri = urls[index]
    print(f"📖 Episode {index} loaded from {episode_file}")
    return uri


def fetch_script(uri: str) -> tuple[dict, list]:
    """Fetch and parse a script from a given URI.

    Args:
        uri: The URL of the episode script to fetch.

    Returns:
        tuple: A tuple containing:
            - indexed (dict): Dictionary mapping line indices to text content.
            - script (list): Full list of script lines.
    """
    headers = {
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'accept-language': 'es-419,es;q=0.9,es-MX;q=0.8,en;q=0.7',
        'priority': 'u=0, i',
        'sec-ch-ua': '"Chromium";v="146", "Not-A.Brand";v="24", "Google Chrome";v="146"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'sec-fetch-dest': 'document',
        'sec-fetch-mode': 'navigate',
        'sec-fetch-site': 'none',
        'sec-fetch-user': '?1',
        'upgrade-insecure-requests': '1',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36',
        # 'cookie': '_gid=GA1.2.1977490328.1775515522; _gat_gtag_UA_120598793_1=1; cf_clearance=wK0obBXZjL.SJ0jRQeaSnC770YobdsMMh5PrrD12MZs-1775515522-1.2.1.1-_JnopdafjTQ0z3J2BiRhdsQOLgqNPSu3ssV81ZS3zA3LrHsUuaB8OlzLjyEx55QSAEwRGq1F5qNLpQepFWzQHA6Kz3wHUtWRkDr10z0zQ5hrSX9Qun8ibcABTA.58x7tYK.ZcKWzgKCsalpQQyHIpdVytpmv2F6pdZMr.rABHaWU6TZwMvNFW97Qcu5JtQ5TzSJeMAyS.ha7yRxQdQR9kE4ucWWuP2vatx7c4ApO4LkpqyLzeH0s6ugsAdoK4e17hGzezzrLkL6WegD3FEBdup8r5l_CEsbMSsXDDnWQxu2Z1vOHNyB0WwwZzW8NJGTA8NakDYvnE0HnxBaQwjtyRw; XSRF-TOKEN=eyJpdiI6IlF1K1BpbUdiMnd3K0FGd0xNTVB6cUE9PSIsInZhbHVlIjoia2IzK1dlQTh5Z0g3ZWZtYVRyRkx1SkpzejZodENZVDN2eHJFZjFUY0MrWkFQZ1lnRVBoQkpvRzdEZFVESmFoL1JQRjRZOU5WaUw5NCtaZFc4QVg1eitsU2xkUE5jcHlKRFc5MThPSldpRnFvSUVHVHhHcmVPck84ZHdWaWV2QloiLCJtYWMiOiJjZjZlOGNmMDQyY2M0ODBmNDQ4ZTM2MzkwMTVmOTlmODc2NGFjNzVjOWMxMzI5NjI0M2IxZTdjOTNhYWFhNjYwIiwidGFnIjoiIn0%3D; subslikescriptcom_session=eyJpdiI6IlRmVHJtSzgxdmNXOVdpaXZ5c3MrUUE9PSIsInZhbHVlIjoiMGJIZzNMcUVlVTVOcWhLTHZHSU9GTHUzeWJ1VTZHNlB4clduOGVUNDcrWnliNUVNOW0yS1lSZGpCTDhZVTNhR21OM1VYMzhMcnVPN2haZFEvZUxpOGEwSmR5NndCajh3QkYvdkhySzZxYURRMytUVkx2R29kS0ttWWJQdnBtUTEiLCJtYWMiOiJjNjBiNmZmNzUxNWUzYjI4ZDRjYTJmYzdmOWEzYjQxMzQxZmNlM2MxZTY2ZjNkZTExNGEyMmY1ZWMwOGNlZjY3IiwidGFnIjoiIn0%3D; _ga_QQC4EHMC7J=GS2.1.s1775515522$o4$g1$t1775515561$j21$l0$h0; _ga=GA1.2.276849642.1772551734',
    }

    response = requests.get(uri, headers=headers)
    print(f"🌐 Fetching script from: {uri}")

    tree = html.fromstring(response.text)
    script = tree.xpath('//div[@class="full-script"]/text()')
    indexed = {str(i): line.strip() for i, line in enumerate(script[:-4]) if line.strip()}
    return indexed, script


def mark_unknown_words(indexed: dict) -> set:
    """Identify lines with vocabulary a B1 Spanish speaker wouldn't know.

    Uses GPT-4 to analyze script lines and flag expressions that would be
    difficult for a B1+ learner, including specific nouns, phrasal verbs,
    mid-high vocabulary, and cultural references.

    Args:
        indexed (dict): Dictionary mapping line indices to text content.

    Returns:
        set: Set of line indices that contain unknown/difficult vocabulary.
    """
    client = OpenAI()
    print(f"🤖 Analyzing {len(indexed)} lines for unknown vocabulary...")

    prompt = f"""You are an English teacher helping a Spanish B1+ speaker reach B2 level.

        Return ONLY the indices of lines where a B1 speaker would likely encounter an UNKNOWN word or expression.

        MARK lines with:
        - Specific nouns: gardening, tent, counterpoint, rant, bluff, exposition
        - Phrasal verbs / idioms: squeezed out, tip-off, called someone's bluff, running away
        - Mid-high vocabulary: steady, slight, valid, settled, attaboy
        - Slang or cultural references a Spanish speaker wouldn't know

        DO NOT MARK lines with:
        - Basic reactions: "Okay", "Bye", "Oh sure", "So...", "What?", "Bad idea"
        - Simple contractions: "I'm", "they're", "don't"
        - Lines under 5 words with only common vocabulary
        - Filler dialogue or hesitations

        Subtitles:
        {json.dumps(indexed, ensure_ascii=False, indent=2)}

        Return ONLY a raw JSON array of integers. Example: [2, 7, 15, 23]"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=2048,
    )
    
    raw = response.choices[0].message.content

    parsed = json.loads(raw)

    if isinstance(parsed, list):
        flagged_indices = set(parsed)
    elif isinstance(parsed, dict):
        first_value = next(iter(parsed.values()))
        if isinstance(first_value, list):
            flagged_indices = set(first_value)
        else:
            flagged_indices = set(parsed.values())


    print(f"✅ {len(flagged_indices)} líneas marcadas: {sorted(flagged_indices)}")
    return flagged_indices


def generate_markdown(script: list, flagged_indices: set) -> None:
    """Generate a markdown study sheet from script lines.

    Creates a markdown file with flagged lines underlined and bolded
    for vocabulary study focus.

    Args:
        script (list): List of all script lines.
        flagged_indices (set): Set of line indices to mark as difficult vocabulary.

    Returns:
        None: Writes output directly to 'study_sheet.md'.
    """
    print(f"📄 Generating markdown with {len(flagged_indices)} flagged lines...")
    lines = []

    for i, line in enumerate(script):
        line_text = re.sub(r'^-\s', r'\- ', line.strip())
        if not line_text:
            continue
        
        if i in flagged_indices:
            lines.append(f"<u>**{line_text}**</u>")
        else:
            lines.append(line_text)

    markdown_output = "\n\n".join(lines)

    with open("study_sheet.md", "w", encoding="utf-8") as f:
        f.write(markdown_output)

    print("📄 Guardado en study_sheet.md")


def main() -> None:
    """Main entry point for the script.

    Orchestrates the workflow: reads episode URL, fetches the script,
    identifies difficult vocabulary, and generates a study markdown file.

    Args:
        None

    Returns:
        None
    """
    print("🚀 Starting episode analysis workflow\n")

    friends = True

    episode = 22 if friends else 48
    episode_file = "friends_episodes.json" if friends else "episodes.json"
    
    uri_episode = read_episode(episode_file, episode)

    indexed, script = fetch_script(uri_episode)

    flagged_indices = mark_unknown_words(indexed)

    generate_markdown(script, flagged_indices)


if __name__ == "__main__":
    main()
