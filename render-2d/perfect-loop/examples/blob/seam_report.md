# Seam check: PASS

- purity t_end.png vs frame 0: max pixel diff 0 -> PASS
- purity t0_again.png vs frame 0: max pixel diff 0 -> PASS
- seam (last -> first): 2.776; median step 0.692; biggest step 7.467; steps beside it 2.406 / 1.880 -> PASS
- loop3 join at frame 210: 2.810 (steps around it 2.168) -> PASS
- loop3 join at frame 420: 2.805 (steps around it 2.165) -> PASS
- look at check/joins.png: the 4 frames around the first join must read as one smooth motion
