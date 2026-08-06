#!/usr/bin/env node
import * as cdk from 'aws-cdk-lib/core';
import { DataPlatformStack } from '../lib/data-platform-stack';

const app = new cdk.App();
new DataPlatformStack(app, 'InfrastructureStack', {
});
