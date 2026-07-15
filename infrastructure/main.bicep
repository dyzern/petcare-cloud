// ============================================================
// PetCare Cloud — Infraestrutura como Código (Bicep)
// Cria todos os recursos Azure necessários para o projeto
// ============================================================

@description('Região Azure onde os recursos serão criados')
param location string = 'francecentral'

@description('Prefixo usado nos nomes dos recursos')
param appName string = 'petcare'

@description('Chave secreta da aplicação Flask')
@secure()
param flaskSecretKey string = uniqueString(resourceGroup().id)

// ============================================================
// STORAGE ACCOUNT (Fotos e Documentos)
// ============================================================

resource storageAccount 'Microsoft.Storage/storageAccounts@2023-01-01' = {
  name: '${appName}storagecb'
  location: location
  sku: {
    name: 'Standard_LRS'
  }
  kind: 'StorageV2'
  properties: {
    accessTier: 'Hot'
    allowBlobPublicAccess: true
    minimumTlsVersion: 'TLS1_2'
  }
}

resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2023-01-01' = {
  parent: storageAccount
  name: 'default'
}

resource photosContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-01-01' = {
  parent: blobService
  name: 'animal-photos'
  properties: {
    publicAccess: 'Blob'
  }
}

resource documentsContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-01-01' = {
  parent: blobService
  name: 'animal-documents'
  properties: {
    publicAccess: 'Blob'
  }
}

// ============================================================
// COSMOS DB (Base de dados NoSQL)
// ============================================================

resource cosmosAccount 'Microsoft.DocumentDB/databaseAccounts@2023-04-15' = {
  name: '${appName}cosmoswe01'
  location: location
  kind: 'GlobalDocumentDB'
  properties: {
    databaseAccountOfferType: 'Standard'
    locations: [
      {
        locationName: location
        failoverPriority: 0
      }
    ]
    capabilities: [
      {
        name: 'EnableServerless'
      }
    ]
    consistencyPolicy: {
      defaultConsistencyLevel: 'Session'
    }
  }
}

resource cosmosDatabase 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases@2023-04-15' = {
  parent: cosmosAccount
  name: 'petcare-db'
  properties: {
    resource: {
      id: 'petcare-db'
    }
  }
}

resource animalsContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2023-04-15' = {
  parent: cosmosDatabase
  name: 'animals'
  properties: {
    resource: {
      id: 'animals'
      partitionKey: {
        paths: ['/id']
        kind: 'Hash'
      }
    }
  }
}

resource vetsContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2023-04-15' = {
  parent: cosmosDatabase
  name: 'vets'
  properties: {
    resource: {
      id: 'vets'
      partitionKey: {
        paths: ['/id']
        kind: 'Hash'
      }
    }
  }
}

resource usersContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2023-04-15' = {
  parent: cosmosDatabase
  name: 'users'
  properties: {
    resource: {
      id: 'users'
      partitionKey: {
        paths: ['/id']
        kind: 'Hash'
      }
    }
  }
}

// ============================================================
// APP SERVICE (Aplicação Flask)
// ============================================================

resource appServicePlan 'Microsoft.Web/serverfarms@2023-01-01' = {
  name: '${appName}-plan'
  location: location
  sku: {
    name: 'B1'
    tier: 'Basic'
  }
  kind: 'linux'
  properties: {
    reserved: true
  }
}

resource appService 'Microsoft.Web/sites@2023-01-01' = {
  name: '${appName}-api'
  location: location
  properties: {
    serverFarmId: appServicePlan.id
    siteConfig: {
      linuxFxVersion: 'PYTHON|3.11'
      appSettings: [
        {
          name: 'SECRET_KEY'
          value: flaskSecretKey
        }
        {
          name: 'ANIMAL_REPOSITORY_PROVIDER'
          value: 'cosmos'
        }
        {
          name: 'PHOTO_STORAGE_PROVIDER'
          value: 'blob'
        }
        {
          name: 'COSMOSDB_URL'
          value: cosmosAccount.properties.documentEndpoint
        }
        {
          name: 'COSMOSDB_KEY'
          value: cosmosAccount.listKeys().primaryMasterKey
        }
        {
          name: 'COSMOSDB_DATABASE'
          value: 'petcare-db'
        }
        {
          name: 'COSMOSDB_CONTAINER_ANIMALS'
          value: 'animals'
        }
        {
          name: 'COSMOSDB_CONTAINER_VETS'
          value: 'vets'
        }
        {
          name: 'COSMOSDB_CONTAINER_USERS'
          value: 'users'
        }
        {
          name: 'BLOB_CONNECTION_STRING'
          value: 'DefaultEndpointsProtocol=https;AccountName=${storageAccount.name};AccountKey=${storageAccount.listKeys().keys[0].value};EndpointSuffix=core.windows.net'
        }
        {
          name: 'BLOB_CONTAINER_PHOTOS'
          value: 'animal-photos'
        }
        {
          name: 'BLOB_CONTAINER_DOCUMENTS'
          value: 'animal-documents'
        }
        {
          name: 'FUNCTION_RELATORIO_URL'
          value: 'https://${functionApp.properties.defaultHostName}/api/relatorio'
        }
      ]
    }
  }
}

// ============================================================
// AZURE FUNCTION (Relatório diário — Flex Consumption)
// ============================================================

resource funcStorageAccount 'Microsoft.Storage/storageAccounts@2023-01-01' = {
  name: '${appName}funcstorage'
  location: location
  sku: {
    name: 'Standard_LRS'
  }
  kind: 'StorageV2'
  properties: {
    minimumTlsVersion: 'TLS1_2'
  }
}

resource flexPlan 'Microsoft.Web/serverfarms@2023-01-01' = {
  name: '${appName}-flex-plan'
  location: location
  sku: {
    name: 'FC1'
    tier: 'FlexConsumption'
  }
  kind: 'functionapp'
  properties: {
    reserved: true
  }
}

resource functionApp 'Microsoft.Web/sites@2023-12-01' = {
  name: '${appName}-functions'
  location: location
  kind: 'functionapp,linux'
  properties: {
    serverFarmId: flexPlan.id
    siteConfig: {
      appSettings: [
        {
          name: 'FUNCTIONS_WORKER_RUNTIME'
          value: 'python'
        }
        {
          name: 'COSMOSDB_URL'
          value: cosmosAccount.properties.documentEndpoint
        }
        {
          name: 'COSMOSDB_KEY'
          value: cosmosAccount.listKeys().primaryMasterKey
        }
        {
          name: 'COSMOSDB_DATABASE'
          value: 'petcare-db'
        }
        {
          name: 'COSMOSDB_CONTAINER_ANIMALS'
          value: 'animals'
        }
        {
          name: 'DEPLOYMENT_STORAGE_CONNECTION_STRING'
          value: 'DefaultEndpointsProtocol=https;AccountName=${funcStorageAccount.name};AccountKey=${funcStorageAccount.listKeys().keys[0].value};EndpointSuffix=core.windows.net'
        }
      ]
    }
    functionAppConfig: {
      deployment: {
        storage: {
          type: 'blobContainer'
          value: '${funcStorageAccount.properties.primaryEndpoints.blob}deployments'
          authentication: {
            type: 'StorageAccountConnectionString'
            storageAccountConnectionStringName: 'DEPLOYMENT_STORAGE_CONNECTION_STRING'
          }
        }
      }
      scaleAndConcurrency: {
        maximumInstanceCount: 40
        instanceMemoryMB: 512
      }
      runtime: {
        name: 'python'
        version: '3.11'
      }
    }
  }
}

// ============================================================
// OUTPUTS — valores úteis após o deploy
// ============================================================

output appServiceUrl string = 'https://${appService.properties.defaultHostName}'
output functionAppUrl string = 'https://${functionApp.properties.defaultHostName}'
output cosmosDbEndpoint string = cosmosAccount.properties.documentEndpoint
output storageAccountName string = storageAccount.name
