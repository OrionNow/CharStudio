extends RefCounted
## Editor units are points or percentages, except for height in centimeters.
const DEFAULTS := {
	"bust":[-50,50], "upper_torso":[-100,100], "calves":[-50,50], "shoulder_width":[-50,50], "arm_thickness":[-50,25],
	"waist":[-50,100], "butt":[-100,50], "hips":[-75,50], "thighs":[-25,50],
	"height_cm":[150,175], "leg_ratio":[-25,25], "rest_drop":[0,200],
	"motion_strength":[0,1000]}
const EDGES := [["hips","thighs"],["bust","upper_torso"],["upper_torso","waist"]]
var bounds := DEFAULTS.duplicate(true)
var height_bounds:Array=[150,175]
var gaps := [null,null,null]

static func domain(key: String) -> Vector2:
	match key:
		"bust": return Vector2(-50,50)
		"height_cm": return Vector2(150,190)
		"rest_drop": return Vector2(0,200)
		"motion_strength": return Vector2(0,1000)
	return Vector2(-100,100)

func config() -> Dictionary:
	return {"bounds":bounds.duplicate(true),"gaps":gaps.duplicate()}

func incident(key: String) -> Array:
	var result := []
	for i in EDGES.size():
		if key in EDGES[i]:
			result.append(i)
	return result

static func num(value: Variant) -> bool:
	return typeof(value) in [TYPE_FLOAT,TYPE_INT] and is_finite(float(value))

func load_settings(data: Variant, migrate_bust: bool = false) -> bool:
	if not data is Dictionary or not data.get("bounds") is Dictionary or not data.get("gaps") is Array:
		return false
	var parsed_bounds := {}
	for key: String in DEFAULTS:
		var b: Variant = data.bounds.get(key, DEFAULTS[key] if key in ["shoulder_width","calves"] else null)
		var hard := domain(key)
		if key=="height_cm":hard.x=height_bounds[0]
		if not b is Array or b.size()!=2 or not num(b[0]) or not num(b[1]):
			return false
		# Older shape files may carry the former defaults or wider custom limits.
		if key=="bust" and migrate_bust and b[0]>=-100 and b[1]<=100 and b[0]<=b[1] and floor(b[0])==b[0] and floor(b[1])==b[1]:
			b = DEFAULTS.bust if int(b[0]) == -100 and int(b[1]) == 25 else [clampi(int(b[0]),-50,50),clampi(int(b[1]),-50,50)]
		if b[0]<hard.x or b[1]>hard.y or b[0]>b[1] or floor(b[0])!=b[0] or floor(b[1])!=b[1]:
			return false
		parsed_bounds[key]=[int(b[0]),int(b[1])]
	if data.gaps.size()!=EDGES.size():
		return false
	var parsed_gaps := []
	for gap: Variant in data.gaps:
		if gap!=null and (not num(gap) or gap<0 or gap>200 or floor(gap)!=gap):
			return false
		parsed_gaps.append(null if gap==null else float(gap))
	var old := config()
	bounds=parsed_bounds
	gaps=parsed_gaps
	if _closed_bounds().is_empty():
		bounds=old.bounds
		gaps=old.gaps
		return false
	return true

func edit(key: String, field: String, raw: String) -> bool:
	if not DEFAULTS.has(key) or field not in ["min","max","gap"]:
		return false
	var draft := config()
	raw=raw.strip_edges()
	if raw!="" and not raw.is_valid_int():
		return false
	if field=="gap":
		for edge: int in incident(key):
			draft.gaps[edge]=null if raw=="" else int(raw)
	else:
		var idx := 0 if field=="min" else 1
		draft.bounds[key][idx]=(height_bounds[idx] if key=="height_cm" else DEFAULTS[key][idx]) if raw=="" else int(raw)
	return load_settings(draft)

static func scale_for(key: String) -> float:
	return 1.0 if key=="height_cm" else 100.0

# Difference constraints. Distance i->j is the upper bound on value[j]-value[i].
# Normalize resting drop so its mass floor is a directed zero-gap constraint.
func _closed_bounds() -> Array:
	var keys := DEFAULTS.keys()
	var n := keys.size()+1
	var d := []
	for i in n:
		var row := []
		row.resize(n)
		row.fill(INF)
		row[i]=0.0
		d.append(row)
	for i in keys.size():
		var key: String=keys[i]
		var step := 1.25 if key=="rest_drop" else 1.0
		d[0][i+1]=float(bounds[key][1])/step
		d[i+1][0]=-float(bounds[key][0])/step
	for e in EDGES.size():
		if gaps[e]==null:
			continue
		var a := keys.find(EDGES[e][0])+1
		var b := keys.find(EDGES[e][1])+1
		d[a][b]=float(gaps[e])
		d[b][a]=float(gaps[e])
	d[keys.find("rest_drop")+1][keys.find("bust")+1]=0.0
	for k in n:
		for i in n:
			for j in n:
				d[i][j]=minf(d[i][j],d[i][k]+d[k][j])
	for i in n:
		if d[i][i]<-0.00001:
			return []
	return d

func resolve(profile: Dictionary, edited: Array) -> Dictionary:
	var keys := DEFAULTS.keys()
	var d := _closed_bounds()
	var order := []
	# An attempt to lower the sag slider stops at this body's floor.
	if edited.size()==1 and edited[0]=="rest_drop":
		order.append("bust")
	for key: Variant in edited+keys:
		if key in keys and key not in order:
			order.append(key)
	var fixed := {0:0.0}
	var result := {}
	for key: String in order:
		var i := keys.find(key)+1
		var low := -INF
		var high := INF
		for j: int in fixed:
			low=maxf(low,fixed[j]-d[i][j])
			high=minf(high,fixed[j]+d[j][i])
		var unit := scale_for(key)/(1.25 if key=="rest_drop" else 1.0)
		var value := clampf(float(profile[key])*unit,low,high)
		fixed[i]=value
		result[key]=value/unit
	return result
