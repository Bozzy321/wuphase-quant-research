# Programme checksum (ck)
Used in chat logs and QuantConnect uploads since 28 Nov 2026, alongside sha256:
h = 0; for i, ch in enumerate(text): h = (h + ord(ch) * ((i % 97) + 1)) % 1000000007
Computed on the decoded text (JavaScript charCodeAt and Python ord agree for the ASCII sources used here).
