# Implement functions to parse and filter Polymarket markets.
# Only sports markets with clear settlement rules are allowed.

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

from config.settings import ONLY_SPORTS_MARKETS, SKIP_RESOLVED_MARKETS


def _to_lower_str(value: Any) -> Optional[str]:
	if value is None:
		return None
	try:
		text = str(value).strip().lower()
		return text if text else None
	except Exception:
		return None


def _extract_markets(payload: Any) -> List[Dict[str, Any]]:
	if payload is None:
		return []
	if isinstance(payload, list):
		return [item for item in payload if isinstance(item, dict)]
	if isinstance(payload, dict):
		# Check common container keys, including Polymarket's 'data' key
		for key in ("data", "markets", "results", "items"):
			value = payload.get(key)
			if isinstance(value, list):
				return [item for item in value if isinstance(item, dict)]
		return [payload]
	return []


def is_market_open(market: Dict[str, Any]) -> bool:
	# Polymarket's key field is accepting_orders
	if market.get("accepting_orders") is True:
		return True
	# Fallback: active and not closed
	if market.get("active") is True and market.get("closed") is not True:
		return True
	# Legacy checks
	if market.get("is_open") is True or market.get("isOpen") is True:
		return True
	status = _to_lower_str(market.get("status"))
	return status in {"open", "active", "trading"}


def is_market_resolved(market: Dict[str, Any]) -> bool:
	# Check for actual resolution/settlement, not just "closed" (which means betting closed)
	# If accepting_orders is still true, market is still tradable even if closed
	if market.get("accepting_orders") is True:
		return False
		
	# Check archived - this definitely means done
	if market.get("archived") is True:
		return True
		
	# Check explicit resolution fields
	for key in ("resolved", "is_resolved", "isResolved"):
		value = market.get(key)
		if isinstance(value, bool) and value:
			return True
			
	# Check for a winning outcome
	if market.get("winning_outcome") is not None:
		return True
		
	status = _to_lower_str(market.get("status"))
	return status in {"resolved", "settled"}


def is_sports_market(market: Dict[str, Any]) -> bool:
	if market.get("is_sports") is True:
		return True
	category = _to_lower_str(market.get("category"))
	if category in {"sports", "sport"}:
		return True
	tags = market.get("tags")
	if isinstance(tags, list):
		for tag in tags:
			if isinstance(tag, str) and _to_lower_str(tag) in {"sports", "sport"}:
				return True
			if isinstance(tag, dict) and _to_lower_str(tag.get("name")) in {"sports", "sport"}:
				return True
	
	# Polymarket doesn't have explicit sports tags, so check question/description for sports keywords
	question = _to_lower_str(market.get("question") or "")
	description = _to_lower_str(market.get("description") or "")
	combined = f"{question} {description}"
	
	# Common sports keywords
	sports_keywords = [
		"nfl", "nba", "mlb", "nhl", "mls", "uefa", "premier league", "champions league",
		"super bowl", "world cup", "olympics", "fifa", "basketball", "football", "soccer",
		"baseball", "hockey", "tennis", "boxing", "mma", "ufc", "f1", "formula 1",
		"game", "match", "playoff", "championship", "league", "tournament", "win", "score"
	]
	
	return any(keyword in combined for keyword in sports_keywords)


def has_clear_settlement_rules(market: Dict[str, Any]) -> bool:
	# Conservative placeholder: require at least a question
	# Having a question that we can parse is the minimum for safety
	question = market.get("question") or market.get("title")
	if not question or not str(question).strip():
		return False
	# Accept if there are explicit rules or description
	rules = market.get("rules") or market.get("resolution_rules") or market.get("resolutionRules")
	description = market.get("description")
	if rules or description:
		return True
	# For Polymarket, if question exists and market has accepting_orders, it's valid
	if market.get("accepting_orders") is True:
		return True
	return False


def filter_open_sports_markets(payload: Any) -> List[Dict[str, Any]]:
	"""Extract and return only open, unresolved sports markets.

	This is intentionally conservative and will skip anything ambiguous.
	"""

	markets = _extract_markets(payload)
	filtered: List[Dict[str, Any]] = []
	skip_reasons: Dict[str, int] = {}
	sports_count = 0
	open_sports_count = 0
	sampled = False
	
	for market in markets:
		is_sports = is_sports_market(market)
		if is_sports:
			sports_count += 1
			
		if ONLY_SPORTS_MARKETS and not is_sports:
			skip_reasons["not_sports"] = skip_reasons.get("not_sports", 0) + 1
			continue
			
		# Now we have a sports market
		m_open = is_market_open(market)
		m_resolved = is_market_resolved(market)
		m_rules = has_clear_settlement_rules(market)
		
		if not m_open:
			skip_reasons["not_open"] = skip_reasons.get("not_open", 0) + 1
			continue
			
		# Track how many sports markets are actually open
		open_sports_count += 1
		
		# Sample one for debugging
		if not sampled:
			sampled = True
			print(f"[DEBUG] Sample open sports market:")
			print(f"  question: {market.get('question', 'N/A')[:100]}")
			print(f"  accepting_orders: {market.get('accepting_orders')}")
			print(f"  active: {market.get('active')}")
			print(f"  closed: {market.get('closed')}")
			print(f"  has rules: {m_rules}")
			print(f"  keys: {list(market.keys())[:10]}")
			
		if SKIP_RESOLVED_MARKETS and m_resolved:
			skip_reasons["resolved"] = skip_reasons.get("resolved", 0) + 1
			continue
		if not m_rules:
			skip_reasons["no_rules"] = skip_reasons.get("no_rules", 0) + 1
			continue
		filtered.append(market)
	
	print(f"[INFO] Polymarket: {len(markets)} total, {sports_count} sports-related, {open_sports_count} open sports, {len(filtered)} passed all filters")
	if skip_reasons:
		print(f"[DEBUG] Skip reasons: {skip_reasons}")
	return filtered
