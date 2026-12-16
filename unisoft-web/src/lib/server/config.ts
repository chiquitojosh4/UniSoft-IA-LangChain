import { env } from 'node:process';

export const BACKEND_URL = (
    env.BACKEND_URL || 'http://127.0.0.1:7777'
).replace(/\/+$/, '');