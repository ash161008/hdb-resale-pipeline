Every file here is one check. It selects the rows that are wrong, so an empty
result means the check passed.

| Folder | Runs | If it finds something |
|---|---|---|
| `1_buildings` | before the building table is made | the build stops |
| `2_facts` | after the fact table is made | the build stops |
| `3_this_release` | after the fact table is made, also on a first build | stops unless `--accept "reason"` |
| `4_previous` | when a release is already live | stops unless `--accept "reason"` |
