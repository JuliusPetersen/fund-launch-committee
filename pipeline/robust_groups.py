"""Sort a manager into bank or insurance network, platform for outside advisers, or boutique, by its register group."""
import re

BANK = re.compile(r"CAIXA|SANTANDER|BILBAO|BANKINTER|SABADELL|BANKIA|KUTXABANK|IBERCAJA|UNICAJA|POPULAR|CAJA LABORAL|LIBERBANK|BANCO COOPERATIVO|IMANTIA|AHORRO CORP|MARE NOSTRUM|CREDIT AGRICOLE|DEUTSCHE|MEDIOLANUM|MAPFRE|MUTUA MADRI|SANTALUCIA|CATALUNYA|ALLIANZ|TREA|CAJA|UBS|J\.P")
PLATFORM = re.compile(r"RENTA 4|ESFERA|ANDBANK|GVC|GESIURIS|INVERSIS|CREDIT ANDORR")
kind = lambda f: "network" if BANK.search(f["group"]) else "platform" if PLATFORM.search(f["group"]) else "boutique"
