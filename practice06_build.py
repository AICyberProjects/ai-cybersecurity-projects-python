"""Short local-lab practice: keep keyword context and verify
target rejection.
"""

from project06_local_lab import find_keywords, scan_ports


def main():
    text = (
        "INFO ready\nINFO root folder selected\nWARN"
        " password omitted\n"
    )
    for match in find_keywords(text):
        print(match["line"], match["text"])
    try:
        scan_ports("192.168.1.1", [80])
    except ValueError as error:
        print("Rejected before any connection:", error)


if __name__ == "__main__":
    main()
