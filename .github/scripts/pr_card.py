"""Draw the pull request card. Only counts are written, never repo names or titles."""
import json
import os
import subprocess
import sys

USER = "ootws1307"
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"


def pull_requests(token):
    """Every PR by USER that this token can see, keyed by id."""
    found, page = {}, 1
    while True:
        env = {**os.environ, "GH_TOKEN": token} if token else None
        out = subprocess.run(
            ["gh", "api", "-X", "GET", "search/issues", "-f", f"q=author:{USER} is:pr",
             "-F", "per_page=100", "-F", f"page={page}"],
            capture_output=True, text=True, check=True, env=env,
        ).stdout
        items = json.loads(out)["items"]
        found.update({item["id"]: item for item in items})
        if len(items) < 100:
            return found
        page += 1


def card(total, merged, opened, closed):
    tiles = [("total", total, "#e6edf3"), ("merged", merged, "#a78bfa"),
             ("open", opened, "#3fb950"), ("closed", closed, "#f85149")]
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 170" width="860" height="170" role="img" '
           f'aria-label="Pull requests: {total} total, {merged} merged, {opened} open, {closed} closed">',
           '<style>@keyframes up{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}'
           '@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}'
           '.t{animation:up .6s ease-out both}.b{transform-origin:30px 0;animation:grow 1.2s .5s ease-out both}</style>',
           '<rect width="860" height="170" rx="14" fill="#0d1117" stroke="#30363d"/>',
           f'<g font-family="{FONT}" text-anchor="middle">']
    for i, (label, value, color) in enumerate(tiles):
        x = 130 + i * 200
        svg.append(f'<g class="t" style="animation-delay:{i * .15:.2f}s">'
                   f'<text x="{x}" y="72" font-size="44" font-weight="700" fill="{color}">{value}</text>'
                   f'<text x="{x}" y="104" font-size="15" fill="#8b949e">{label}</text></g>')
    svg.append('</g><rect x="30" y="132" width="800" height="10" rx="5" fill="#21262d"/><g class="b">')
    x = 30.0
    for _, value, color in tiles[1:]:
        width = 800 * value / max(merged + opened + closed, 1)
        svg.append(f'<rect x="{x:.1f}" y="132" width="{width:.1f}" height="10" fill="{color}"/>')
        x += width
    svg.append("</g></svg>")
    return "".join(svg)


if __name__ == "__main__":
    # A fine-grained token covers one owner, so results from several are merged.
    # With none set (local run) the logged-in gh account is used.
    names = ("PR_STATS_TOKEN", "PR_STATS_TOKEN_PERSONAL")
    tokens = [os.environ[n] for n in names if os.environ.get(n)] or [None]
    prs, broken = {}, False
    for name, token in zip([n for n in names if os.environ.get(n)] or ["gh login"], tokens):
        try:
            found = pull_requests(token)
        except subprocess.CalledProcessError as error:
            # GitHub's own message only; the token is never part of it.
            print(f"{name}: {error.stderr.strip()}")
            broken = True
            continue
        print(f"{name}: sees {len(found)} pull requests")
        prs.update(found)
    if broken:
        sys.exit(1)
    merged = sum(1 for p in prs.values() if p["pull_request"].get("merged_at"))
    opened = sum(1 for p in prs.values() if p["state"] == "open")
    # A token without private access would silently shrink the numbers.
    if not any("/raycast/" not in p["repository_url"] for p in prs.values()):
        sys.exit("The tokens cannot see private pull requests; check their repository access.")
    with open(sys.argv[1], "w") as f:
        f.write(card(len(prs), merged, opened, len(prs) - merged - opened))
