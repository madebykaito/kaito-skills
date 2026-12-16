# Seam check: PASS

- purity t_end.png vs frame 0: max pixel diff 0 -> PASS
- purity t0_again.png vs frame 0: max pixel diff 0 -> PASS
- seam (last -> first): 0.210; median step 0.527; biggest step 5.021; steps beside it 0.174 / 0.210 -> PASS
- loop3 join at frame 210: 0.234 (steps around it 0.209) -> PASS
- loop3 join at frame 420: 0.227 (steps around it 0.207) -> PASS
- look at check/joins.png: the 4 frames around the first join must read as one smooth motion
