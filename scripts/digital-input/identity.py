import hashlib

def identidad(system,path):
    return hashlib.sha256((system+'\n'+path).encode()).hexdigest()[:15]
