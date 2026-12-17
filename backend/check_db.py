"""Check MongoDB for persisted training sessions."""
import asyncio, sys
sys.path.insert(0, '.')

async def main():
    from motor.motor_asyncio import AsyncIOMotorClient
    client = AsyncIOMotorClient('mongodb://localhost:27017')
    db = client['medfed']

    # Count sessions
    count = await db.training_sessions.count_documents({})
    print('Total sessions in MongoDB: ' + str(count))

    # Show latest 3
    cursor = db.training_sessions.find({}, {'_id':0,'session_id':1,'status':1,'dataset_type':1,
        'strategy':1,'num_rounds':1,'client_metrics':1,'round_metrics':1}
    ).sort('end_time', -1).limit(3)
    sessions = await cursor.to_list(3)

    for s in sessions:
        cm = s.get('client_metrics', [])
        rm = s.get('round_metrics', [])
        print('\n  session: ' + s.get('session_id','')[:12] + '...')
        print('  status: ' + s.get('status',''))
        print('  dataset: ' + s.get('dataset_type','') + '  strategy: ' + s.get('strategy',''))
        print('  client_metrics count: ' + str(len(cm)))
        print('  round_metrics count: ' + str(len(rm)))
        if cm:
            print('  first client_metric keys: ' + str(list(cm[0].keys())[:6]))
        if rm:
            r = [x for x in rm if x.get('global_accuracy') is not None]
            if r:
                last = r[-1]
                print('  last round acc: ' + str(round(last.get('global_accuracy',0)*100,2)) + '%')

asyncio.run(main())
