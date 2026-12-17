FILES="src/contract/events.generated.ts src/contract/openapi.generated"
UNSYNCED="$(git status --porcelain -- $FILES | grep '^.[^ ]')"

if [ -n "$UNSYNCED" ]; then
  echo "❌ Code généré désynchronisé du contrat."
  echo "   Lance 'npm run contract:types && npm run contract:api' puis commite le résultat."
  echo
  echo "$UNSYNCED"
  echo
  git --no-pager diff -- $FILES
  exit 1
fi
echo "✅ Code généré à jour."
