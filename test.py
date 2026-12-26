import os, gc
print(os.listdir())   # Files in the board's current directory
gc.collect()
print(gc.mem_free())  # Bytes currently free in the Python heap
