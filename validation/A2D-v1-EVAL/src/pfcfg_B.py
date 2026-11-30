LABEL = "PREFLIGHT-B discovery markets 2022+"
START, END = (2022, 6, 1), (2026, 11, 27)
MARKETS = {'equity': ['ES', 'NQ', 'RTY', 'NKD'], 'rates': ['ZT', 'ZF', 'ZN', 'ZB'], 'fx': ['6E', '6J', '6B', '6A'], 'metals': ['GC', 'SI', 'HG'], 'energy': ['CL', 'NG'], 'ags': ['ZW', 'ZC', 'ZS']}
PHYSICAL = ['ags', 'metals', 'rates']
PHYSICAL = set(PHYSICAL)
CYCLE = {'ES': (3, 6, 9, 12), 'NQ': (3, 6, 9, 12), 'RTY': (3, 6, 9, 12), 'NKD': (3, 6, 9, 12), 'ZT': (3, 6, 9, 12), 'ZF': (3, 6, 9, 12), 'ZN': (3, 6, 9, 12), 'ZB': (3, 6, 9, 12), '6E': (3, 6, 9, 12), '6J': (3, 6, 9, 12), '6B': (3, 6, 9, 12), '6A': (3, 6, 9, 12), 'GC': (2, 4, 6, 8, 10, 12), 'SI': (3, 5, 7, 9, 12), 'HG': (3, 5, 7, 9, 12), 'CL': (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12), 'NG': (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12), 'ZW': (3, 5, 7, 9, 12), 'ZC': (3, 5, 7, 9, 12), 'ZS': (1, 3, 5, 7, 11)}
NEXT_MONTH_CONTRACT = set(['CL', 'NG'])
