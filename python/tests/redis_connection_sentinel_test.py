import unittest
from unittest.mock import patch

from redis.asyncio.sentinel import Sentinel, SentinelConnectionPool

from bullmq.redis_connection import RedisConnection


class TestRedisConnectionSentinel(unittest.TestCase):
    @patch.object(RedisConnection, 'loadCommands')
    def test_sentinel_master_client_default(self, _mock_load):
        conn = RedisConnection({
            'sentinels': [('h1', 26379), ('h2', 26380)],
            'name': 'mymaster',
        })

        self.assertIsInstance(conn.sentinel, Sentinel)
        self.assertEqual(len(conn.sentinel.sentinels), 2)

        pool = conn.conn.connection_pool
        self.assertIsInstance(pool, SentinelConnectionPool)
        self.assertEqual(pool.service_name, 'mymaster')
        self.assertTrue(pool.is_master)

    @patch.object(RedisConnection, 'loadCommands')
    def test_sentinel_accepts_dict_entries(self, _mock_load):
        conn = RedisConnection({
            'sentinels': [{'host': 'h1', 'port': 26379}, {'host': 'h2'}],
            'name': 'mymaster',
        })

        addresses = [
            (
                client.connection_pool.connection_kwargs['host'],
                client.connection_pool.connection_kwargs['port'],
            )
            for client in conn.sentinel.sentinels
        ]
        # Dict entries without an explicit port default to 26379, matching the
        # Redis Sentinel default port.
        self.assertEqual(addresses, [('h1', 26379), ('h2', 26379)])

    @patch.object(RedisConnection, 'loadCommands')
    def test_sentinel_slave_role(self, _mock_load):
        conn = RedisConnection({
            'sentinels': [('h1', 26379)],
            'name': 'mymaster',
            'role': 'slave',
        })

        self.assertFalse(conn.conn.connection_pool.is_master)

    @patch.object(RedisConnection, 'loadCommands')
    def test_sentinel_password_propagation(self, _mock_load):
        conn = RedisConnection({
            'sentinels': [('h1', 26379)],
            'name': 'mymaster',
            'password': 'master-pw',
            'sentinel_password': 'sentinel-pw',
            'sentinel_username': 'sentinel-user',
        })

        # Master client password is configured on the pool's connection kwargs.
        self.assertEqual(
            conn.conn.connection_pool.connection_kwargs.get('password'),
            'master-pw',
        )
        # Sentinel-only credentials live in sentinel_kwargs and are used when
        # talking to sentinel nodes (not the master).
        self.assertEqual(
            conn.sentinel.sentinel_kwargs,
            {'password': 'sentinel-pw', 'username': 'sentinel-user'},
        )

    @patch.object(RedisConnection, 'loadCommands')
    def test_sentinel_camelcase_aliases(self, _mock_load):
        conn = RedisConnection({
            'sentinels': [('h1', 26379)],
            'name': 'mymaster',
            'sentinelPassword': 'sentinel-pw',
            'sentinelUsername': 'sentinel-user',
        })

        self.assertEqual(
            conn.sentinel.sentinel_kwargs,
            {'password': 'sentinel-pw', 'username': 'sentinel-user'},
        )

    @patch.object(RedisConnection, 'loadCommands')
    def test_sentinel_decode_responses_propagated(self, _mock_load):
        conn = RedisConnection({
            'sentinels': [('h1', 26379)],
            'name': 'mymaster',
        })

        self.assertTrue(
            conn.sentinel.connection_kwargs.get('decode_responses')
        )

    @patch.object(RedisConnection, 'loadCommands')
    def test_sentinel_missing_name_raises(self, _mock_load):
        with self.assertRaises(ValueError):
            RedisConnection({'sentinels': [('h1', 26379)]})

    @patch.object(RedisConnection, 'loadCommands')
    def test_sentinel_invalid_role_raises(self, _mock_load):
        with self.assertRaises(ValueError):
            RedisConnection({
                'sentinels': [('h1', 26379)],
                'name': 'mymaster',
                'role': 'replica',
            })

    @patch.object(RedisConnection, 'loadCommands')
    def test_plain_dict_path_still_used_when_no_sentinels(self, _mock_load):
        conn = RedisConnection({'host': 'localhost'})
        # Sentinel branch must not be taken for regular standalone connections.
        self.assertIsNone(conn.sentinel)
        self.assertTrue(conn.conn.single_connection_client)


if __name__ == '__main__':
    unittest.main()
