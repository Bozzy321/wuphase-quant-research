LABEL = "PREFLIGHT-A reserved markets"
START, END = (2009, 6, 1), (2022, 12, 31)
MARKETS = {'equity': ['YM'], 'fx': ['6C', '6S'], 'metals': ['PL', 'PA'], 'energy': ['HO', 'RB'], 'ags': ['ZL', 'ZM'], 'livestock': ['HE']}
PHYSICAL = ['ags', 'metals', 'rates']
PHYSICAL = set(PHYSICAL)
CYCLE = {'YM': (3, 6, 9, 12), '6C': (3, 6, 9, 12), '6S': (3, 6, 9, 12), 'PL': (1, 4, 7, 10), 'PA': (3, 6, 9, 12), 'HO': (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12), 'RB': (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12), 'ZL': (1, 3, 5, 7, 12), 'ZM': (1, 3, 5, 7, 12), 'HE': (2, 4, 5, 6, 7, 8, 10, 12)}
NEXT_MONTH_CONTRACT = set(['HO', 'RB'])
