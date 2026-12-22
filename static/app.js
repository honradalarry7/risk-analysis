angular.module('churnApp', []).controller('DashboardCtrl', ['$http', function ($http) {
  var vm = this;
  vm.summary = { totals: {}, bands: [], contracts: [] };
  vm.models = {};
  vm.customers = [];
  vm.filter = 'high';
  vm.page = 1;
  vm.pages = 1;

  function fail() {
    vm.error = 'Could not load data. Run "python -m churn.pipeline" first, then restart the API.';
  }

  vm.band = function (name) {
    return vm.summary.bands.filter(function (b) { return b.band === name; })[0] || {};
  };

  vm.go = function (page) {
    $http.get('/api/customers', { params: { band: vm.filter, page: page, size: 15 } })
      .then(function (res) {
        vm.customers = res.data.items;
        vm.page = res.data.page;
        vm.pages = Math.max(Math.ceil(res.data.total / res.data.size), 1);
      }, fail);
  };

  vm.setBand = function (band) {
    vm.filter = band;
    vm.go(1);
  };

  $http.get('/api/summary').then(function (res) { vm.summary = res.data; }, fail);
  $http.get('/api/models').then(function (res) { vm.models = res.data; }, fail);
  vm.go(1);
}]);
