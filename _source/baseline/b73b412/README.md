# Files of production commit b73b412 used as comparison references

`scripts/migration/checks.py` (`Site.baseline`) compares the files that must stay unchanged (robots.txt, CNAME, Bing and IndexNow key files, the IndexNow workflow and script, the 11 legacy redirect stubs, the consent scripts) and the old sitemap with these copies. They were extracted byte-identical from commit `b73b4120f51475933ec149b043e2adfbca370439`, so validation no longer reads Git history. Do not edit them.
