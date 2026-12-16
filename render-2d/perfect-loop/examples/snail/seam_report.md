# Seam check: PASS

- purity t_end.png vs frame 0: max pixel diff 0 -> PASS
- purity t0_again.png vs frame 0: max pixel diff 0 -> PASS
- seam (last -> first): 0.097; median step 0.404; biggest step 3.511; steps beside it 0.164 / 0.085 -> PASS
- loop3 join at frame 210: 0.130 (steps around it 0.155) -> PASS
- loop3 join at frame 420: 0.131 (steps around it 0.154) -> PASS
- look at check/joins.png: the 4 frames around the first join must read as one smooth motion
